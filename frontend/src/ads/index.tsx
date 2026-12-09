/**
 * Google AdMob (banner, interstitial, rewarded) + Google UMP consent (GDPR) + iOS ATT.
 * The native module is required lazily: Expo Go has no AdMob code, so ads stay disabled there
 * instead of crashing. Real ads only run in a development / store build.
 * Ad unit IDs come from EXPO_PUBLIC_ADMOB_* (empty = Google test units).
 */
import Constants, { ExecutionEnvironment } from "expo-constants";
import { useEffect, useState } from "react";
import { Platform, View } from "react-native";

const TEST = {
  android: { banner: "ca-app-pub-3940256099942544/6300978111", interstitial: "ca-app-pub-3940256099942544/1033173712", rewarded: "ca-app-pub-3940256099942544/5224354917" },
  ios: { banner: "ca-app-pub-3940256099942544/2934735716", interstitial: "ca-app-pub-3940256099942544/4411468910", rewarded: "ca-app-pub-3940256099942544/1712485313" },
};
const isIOS = Platform.OS === "ios";
const unit = (kind: "banner" | "interstitial" | "rewarded") => {
  const env = {
    banner: isIOS ? process.env.EXPO_PUBLIC_ADMOB_BANNER_IOS : process.env.EXPO_PUBLIC_ADMOB_BANNER_ANDROID,
    interstitial: isIOS ? process.env.EXPO_PUBLIC_ADMOB_INTERSTITIAL_IOS : process.env.EXPO_PUBLIC_ADMOB_INTERSTITIAL_ANDROID,
    rewarded: isIOS ? process.env.EXPO_PUBLIC_ADMOB_REWARDED_IOS : process.env.EXPO_PUBLIC_ADMOB_REWARDED_ANDROID,
  }[kind];
  return env || TEST[isIOS ? "ios" : "android"][kind];
};

let lib: any = undefined;
function ads(): any {
  if (lib !== undefined) return lib;
  if (Constants.executionEnvironment === ExecutionEnvironment.StoreClient) return (lib = null); // Expo Go
  try {
    lib = require("react-native-google-mobile-ads");
  } catch {
    lib = null;
  }
  return lib;
}

let ready = false;
const listeners = new Set<() => void>();
let personalized = true;
let interstitial: any = null;
let interstitialLoaded = false;
let rewarded: any = null;
let rewardedLoaded = false;
let finishedCount = 0;

function loadInterstitial() {
  const m = ads();
  interstitial = m.InterstitialAd.createForAdRequest(unit("interstitial"), { requestNonPersonalizedAdsOnly: !personalized });
  interstitialLoaded = false;
  interstitial.addAdEventListener(m.AdEventType.LOADED, () => (interstitialLoaded = true));
  interstitial.addAdEventListener(m.AdEventType.CLOSED, loadInterstitial);
  interstitial.addAdEventListener(m.AdEventType.ERROR, () => (interstitialLoaded = false));
  interstitial.load();
}

function loadRewarded() {
  const m = ads();
  rewarded = m.RewardedAd.createForAdRequest(unit("rewarded"), { requestNonPersonalizedAdsOnly: !personalized });
  rewardedLoaded = false;
  rewarded.addAdEventListener(m.RewardedAdEventType.LOADED, () => (rewardedLoaded = true));
  rewarded.addAdEventListener(m.AdEventType.ERROR, () => (rewardedLoaded = false));
  rewarded.load();
}

/** Call once at launch: UMP consent form → (iOS) ATT → SDK init → preload. Never throws. */
export async function initAds() {
  const m = ads();
  if (!m || ready) return;
  try {
    const info = await m.AdsConsent.gatherConsent();
    if (!info.canRequestAds) return;
    try {
      const choices = await m.AdsConsent.getUserChoices();
      personalized = !!choices.selectPersonalisedAds;
    } catch {
      personalized = false;
    }
    if (isIOS) {
      const gdpr = await m.AdsConsent.getGdprApplies().catch(() => false);
      const purposes: string = await m.AdsConsent.getPurposeConsents().catch(() => "");
      if (!gdpr || purposes.startsWith("1")) {
        const { requestTrackingPermissionsAsync } = require("expo-tracking-transparency");
        await requestTrackingPermissionsAsync().catch(() => null);
      }
    }
    await m.default().initialize();
    ready = true;
    listeners.forEach((l) => l());
    loadInterstitial();
    loadRewarded();
  } catch (e) {
    console.warn("Ads unavailable", e);
  }
}

export const adsReady = () => ready;

/** Shows an interstitial after every `n` finished quizzes, only if one is already loaded. */
export async function showInterstitialEvery(n: number) {
  if (!ready) return;
  finishedCount += 1;
  if (finishedCount % n !== 0 || !interstitialLoaded) return;
  interstitialLoaded = false;
  await interstitial.show().catch(() => null);
}

export const rewardedReady = () => ready && rewardedLoaded;

/** Resolves true only when the user actually earned the reward. */
export function showRewarded(): Promise<boolean> {
  const m = ads();
  if (!rewardedReady()) return Promise.resolve(false);
  rewardedLoaded = false;
  return new Promise((resolve) => {
    let earned = false;
    const offEarn = rewarded.addAdEventListener(m.RewardedAdEventType.EARNED_REWARD, () => (earned = true));
    const offClose = rewarded.addAdEventListener(m.AdEventType.CLOSED, () => {
      offEarn();
      offClose();
      loadRewarded();
      resolve(earned);
    });
    rewarded.show().catch(() => {
      offEarn();
      offClose();
      loadRewarded();
      resolve(false);
    });
  });
}

/** Anchored adaptive banner; renders nothing when ads are unavailable or fail to load. */
export function AdBanner({ testID }: { testID?: string }) {
  const [failed, setFailed] = useState(false);
  const [, setTick] = useState(0);
  useEffect(() => {
    const l = () => setTick((t) => t + 1);
    listeners.add(l);
    return () => {
      listeners.delete(l);
    };
  }, []);
  const m = ads();
  if (!m || !ready || failed) return null;
  const { BannerAd, BannerAdSize } = m;
  return (
    <View testID={testID} style={{ alignItems: "center" }}>
      <BannerAd
        unitId={unit("banner")}
        size={BannerAdSize.ANCHORED_ADAPTIVE_BANNER}
        requestOptions={{ requestNonPersonalizedAdsOnly: !personalized }}
        onAdFailedToLoad={() => setFailed(true)}
      />
    </View>
  );
}
