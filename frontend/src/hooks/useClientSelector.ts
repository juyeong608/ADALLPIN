import { useSelector } from 'react-redux';
import { RootState } from '../app/store';

export const useClientSelector = () => {
  const selectedClient = useSelector((state: RootState) => state.campaign.selectedClient);
  const clientList = useSelector((state: RootState) => state.campaign.clientList);

  return {
    selectedClient,
    clientList,
  };
};