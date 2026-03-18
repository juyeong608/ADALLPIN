import { useEffect, useRef } from 'react';
import { useDispatch } from 'react-redux';
import {
  setWsConnected,
  updateLayerStatus,
  updateLayerOutput,
  addLog,
  updateTaskStatus,
  resetLayers,
} from '../features/agentChat/agentChatSlice';

// 세션 ID 생성 (컴포넌트 외부에서 한 번만 생성)
const SESSION_ID = Math.random().toString(36).substring(7);

export const useAgentWebSocket = () => {
  const dispatch = useDispatch();
  const ws = useRef<WebSocket | null>(null);
  const reconnectTimeout = useRef<number>();

  const connect = () => {
    try {
      const wsUrl = `ws://localhost:8000/api/agent/ws/${SESSION_ID}`;
      console.log('Connecting to WebSocket:', wsUrl);

      ws.current = new WebSocket(wsUrl);

      ws.current.onopen = () => {
        console.log('WebSocket connected to backend');
        dispatch(setWsConnected(true));
        dispatch(addLog({
          time: new Date().toLocaleTimeString('ko-KR'),
          message: '백엔드 에이전트 연결 성공',
          type: 'success',
        }));
      };

      ws.current.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data);
          console.log('WebSocket message received:', message);

          // 백엔드 메시지 타입에 따라 처리
          switch (message.type) {
            case 'layer_start':
              dispatch(updateLayerStatus({
                layer: message.layer,
                status: 'running'
              }));
              dispatch(addLog({
                time: new Date().toLocaleTimeString('ko-KR'),
                message: `[${message.layer}] 레이어 시작`,
                type: 'info',
              }));
              break;

            case 'layer_update':
              dispatch(updateLayerStatus({
                layer: message.layer,
                status: message.status
              }));
              if (message.output) {
                dispatch(updateLayerOutput({
                  layer: message.layer,
                  output: message.output
                }));
              }
              break;

            case 'layer_complete':
              dispatch(updateLayerStatus({
                layer: message.layer,
                status: 'completed'
              }));
              if (message.output) {
                dispatch(updateLayerOutput({
                  layer: message.layer,
                  output: message.output
                }));
              }
              dispatch(addLog({
                time: new Date().toLocaleTimeString('ko-KR'),
                message: `[${message.layer}] 레이어 완료`,
                type: 'success',
              }));
              break;

            case 'task_update':
              if (message.task_id && message.status) {
                dispatch(updateTaskStatus({
                  id: message.task_id,
                  status: message.status
                }));
              }
              break;

            case 'complete':
              dispatch(addLog({
                time: new Date().toLocaleTimeString('ko-KR'),
                message: '작업 완료',
                type: 'success',
              }));
              // Response layer 완료 처리
              dispatch(updateLayerStatus({
                layer: 'response',
                status: 'completed'
              }));
              break;

            case 'error':
              dispatch(addLog({
                time: new Date().toLocaleTimeString('ko-KR'),
                message: `오류: ${message.error}`,
                type: 'error',
              }));
              break;

            case 'hitl_request':
              // HITL 요청 처리
              console.log('HITL request:', message);
              dispatch(updateLayerStatus({
                layer: 'execution',
                status: 'waiting_hitl'
              }));
              dispatch(addLog({
                time: new Date().toLocaleTimeString('ko-KR'),
                message: `[HITL] ${message.message}`,
                type: 'warn',
              }));
              break;

            case 'log':
              dispatch(addLog({
                time: new Date().toLocaleTimeString('ko-KR'),
                message: message.message,
                type: message.level as any,
              }));
              break;

            default:
              console.log('Unknown message type:', message.type);
          }
        } catch (error) {
          console.error('Failed to parse WebSocket message:', error);
        }
      };

      ws.current.onclose = () => {
        dispatch(setWsConnected(false));
        dispatch(addLog({
          time: new Date().toLocaleTimeString('ko-KR'),
          message: '백엔드 연결 끊김',
          type: 'warn',
        }));

        // 5초 후 재연결 시도
        reconnectTimeout.current = setTimeout(() => {
          console.log('Attempting to reconnect...');
          connect();
        }, 5000) as unknown as number;
      };

      ws.current.onerror = (error) => {
        console.error('WebSocket error:', error);
        dispatch(addLog({
          time: new Date().toLocaleTimeString('ko-KR'),
          message: 'WebSocket 연결 오류',
          type: 'error',
        }));
      };
    } catch (error) {
      console.error('Failed to connect WebSocket:', error);
    }
  };

  const sendMessage = async (message: any) => {
    // 레이어 초기화
    dispatch(resetLayers());

    // Cognitive 레이어 시작
    dispatch(updateLayerStatus({
      layer: 'cognitive',
      status: 'running'
    }));

    try {
      // REST API를 통해 에이전트 실행 요청
      const response = await fetch('http://localhost:8000/api/agent/run-async', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          session_id: SESSION_ID,
          message: typeof message === 'string' ? message : message.message,
          language: 'ko',
        }),
      });

      if (!response.ok) {
        throw new Error(`HTTP error! status: ${response.status}`);
      }

      const result = await response.json();
      console.log('Agent run started:', result);

      // WebSocket이 연결되어 있지 않으면 연결
      if (!ws.current || ws.current.readyState !== WebSocket.OPEN) {
        connect();
      }
    } catch (error) {
      console.error('Failed to start agent:', error);
      dispatch(addLog({
        time: new Date().toLocaleTimeString('ko-KR'),
        message: '에이전트 실행 실패',
        type: 'error',
      }));
    }
  };

  useEffect(() => {
    connect();

    return () => {
      if (reconnectTimeout.current) {
        clearTimeout(reconnectTimeout.current);
      }
      if (ws.current) {
        ws.current.close();
      }
    };
  }, []);

  return { sendMessage, sessionId: SESSION_ID };
};