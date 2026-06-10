import { useEffect } from 'react';
import { View } from 'react-native';
import * as Notifications from 'expo-notifications';
import * as Device from 'expo-device';
import * as Application from 'expo-application';

Notifications.setNotificationHandler({
  handleNotification: async () => ({
    shouldShowBanner: true,
    shouldShowList: true,
    shouldPlaySound: true,
    shouldSetBadge: false,
  }),
});

export default function App() {
  useEffect(() => {
    registerDevice();

    const subscription =
      Notifications.addNotificationReceivedListener(
        notification => {
          console.log('NOTIFICATION RECEIVED');
          console.log(notification);
        }
      );

    return () => subscription.remove();
  }, []);

  async function registerDevice() {
    try {
      if (!Device.isDevice) {
        console.log('Physical device required');
        return;
      }

      await Notifications.setNotificationChannelAsync(
        'default',
        {
          name: 'default',
          importance:
            Notifications.AndroidImportance.MAX,
        }
      );

      const { status } =
        await Notifications.requestPermissionsAsync();

      if (status !== 'granted') {
        console.log('Permission denied');
        return;
      }

      const tokenData =
        await Notifications.getExpoPushTokenAsync({
          projectId:
            'aff80d50-ec7a-4753-811b-dbb83a11336f',
        });

      console.log('EXPO TOKEN:', tokenData.data);
      

      const userId = Application.androidId || `user-${Math.floor(Math.random() * 100000)}`;

      const response = await fetch(
        'https://smudgeless-nakia-speedless.ngrok-free.dev/device/register',
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
          },
          body: JSON.stringify({
            user_id: userId,
            token: tokenData.data,
            platform: 'android',
          }),
        }
      );

      console.log(await response.text());
    } catch (err) {
      console.log('ERROR:', err);
    }
  }

  return <View style={{ flex: 1 }} />;
}