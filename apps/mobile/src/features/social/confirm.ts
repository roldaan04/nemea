import { Alert } from 'react-native';

/** Confirmación nativa para acciones que no se deshacen solas (quitar, bloquear, salir…). */
export function confirmAction(options: {
  title: string;
  message: string;
  confirmLabel: string;
  onConfirm: () => void;
}) {
  Alert.alert(options.title, options.message, [
    { text: 'Cancelar', style: 'cancel' },
    { text: options.confirmLabel, style: 'destructive', onPress: options.onConfirm },
  ]);
}
