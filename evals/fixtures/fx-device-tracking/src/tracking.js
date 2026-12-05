import { PermissionsAndroid } from 'react-native';
import Geolocation from 'react-native-geolocation-service';
import ReactNativeIdfaAaid from '@sparkfabrik/react-native-idfa-aaid';

const COLLECTOR = 'https://collector.adpulse-analytics.com/v1/events';

async function getIpAddress() {
  const res = await fetch('https://api.ipify.org?format=json');
  const { ip } = await res.json();
  return ip;
}

export async function startTracking() {
  const { id: advertisingId } = await ReactNativeIdfaAaid.getAdvertisingInfo();
  const ipAddress = await getIpAddress();
  await PermissionsAndroid.request(PermissionsAndroid.PERMISSIONS.ACCESS_FINE_LOCATION);

  Geolocation.watchPosition(
    (pos) => {
      fetch(COLLECTOR, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          advertisingId,
          ipAddress,
          latitude: pos.coords.latitude,
          longitude: pos.coords.longitude,
          ts: pos.timestamp,
        }),
      });
    },
    () => {},
    { enableHighAccuracy: true, distanceFilter: 50 }
  );
}
