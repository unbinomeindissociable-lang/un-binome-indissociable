// Web: AdMob does not exist on web — every helper is a no-op.
export async function initAds() {}
export const adsReady = () => false;
export async function showInterstitialEvery(_n: number) {}
export const rewardedReady = () => false;
export async function showRewarded(): Promise<boolean> {
  return false;
}
export function AdBanner(_: { testID?: string }) {
  return null;
}
