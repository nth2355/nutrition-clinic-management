import { useEffect, useState } from 'react';

export function useHashRoute() {
  const read = () => window.location.hash;
  const [hash, setHash] = useState(read);

  useEffect(() => {
    const update = () => setHash(read());
    window.addEventListener('hashchange', update);
    return () => window.removeEventListener('hashchange', update);
  }, []);

  return hash;
}
