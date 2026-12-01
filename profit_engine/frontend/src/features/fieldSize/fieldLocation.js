// UI acceptance threshold for a location aid, not a survey accuracy guarantee.
export const FIELD_LOCATION_ACCURACY = 25;
export function watchFieldLocation(geolocation, onResult, onError, onProgress) {
  let best = null, stopped = false, watchId;
  const stop = () => {
    stopped = true;
    clearTimeout(timer);
    if (watchId !== undefined) geolocation.clearWatch(watchId);
  };
  const finish = () => {
    if (stopped) return;
    stop();
    if (best) onResult(best);
    else onError({code: 3});
  };
  const timer = setTimeout(finish, 20000);
  try {
    watchId = geolocation.watchPosition(position => {
      if (stopped) return;
      const {latitude: lat, longitude: lon, accuracy} = position.coords;
      if (!Number.isFinite(lat) || Math.abs(lat) > 90 || !Number.isFinite(lon) || Math.abs(lon) > 180 || !Number.isFinite(accuracy) || accuracy <= 0) return;
      if (!best || accuracy < best.accuracy) best = {lat, lon, accuracy};
      if (best.accuracy <= FIELD_LOCATION_ACCURACY) finish();
      else onProgress(best);
    }, failure => {
      if (stopped) return;
      if (failure.code === 1) { stop(); onError(failure); }
      else if (best) finish();
      // Without a fix, keep waiting until the overall deadline.
    }, {enableHighAccuracy: true, maximumAge: 0, timeout: 20000});
    // Also clean up implementations that invoke the callback synchronously.
    if (stopped) geolocation.clearWatch(watchId);
  } catch {
    if (!stopped) { stop(); onError({code: 2}); }
  }
  return stop;
}
