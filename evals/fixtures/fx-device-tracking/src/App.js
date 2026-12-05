import React, { useEffect, useState } from 'react';
import { FlatList, SafeAreaView, Text } from 'react-native';
import LogRocket from '@logrocket/react-native';
import { startTracking } from './tracking';

LogRocket.init('pasalubong/deals-app');

export default function App() {
  const [deals, setDeals] = useState([]);

  useEffect(() => {
    startTracking();
    fetch('https://api.pasalubong.example.ph/deals')
      .then((r) => r.json())
      .then(setDeals);
  }, []);

  return (
    <SafeAreaView>
      <FlatList
        data={deals}
        keyExtractor={(d) => String(d.id)}
        renderItem={({ item }) => <Text>{item.title}</Text>}
      />
    </SafeAreaView>
  );
}
