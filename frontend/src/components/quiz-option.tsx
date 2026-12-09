import { useEffect } from "react";
import { Pressable, Text, View } from "react-native";
import Animated, {
  FadeInDown,
  useAnimatedStyle,
  useSharedValue,
  withSequence,
  withSpring,
  withTiming,
  ZoomIn,
} from "react-native-reanimated";

import { Icon } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type TileState = "idle" | "selected" | "correct" | "wrong" | "missed";

/** Chunky answer tile: pop on select, bounce when correct, shake when wrong. */
export function QuizOption({ index, text, state, multiple, locked, onPress }: {
  index: number; text: string; state: TileState; multiple: boolean; locked: boolean; onPress: () => void;
}) {
  const { colors } = useTheme();
  const styles = useStyles();
  const scale = useSharedValue(1);
  const shift = useSharedValue(0);
  const press = useSharedValue(0);

  useEffect(() => {
    if (state === "selected") scale.value = withSequence(withTiming(0.95, { duration: 70 }), withSpring(1, { damping: 8, stiffness: 260 }));
    if (state === "correct") scale.value = withSequence(withTiming(1.06, { duration: 140 }), withSpring(1, { damping: 6, stiffness: 200 }));
    if (state === "wrong")
      shift.value = withSequence(
        withTiming(-10, { duration: 50 }), withTiming(10, { duration: 70 }), withTiming(-7, { duration: 60 }),
        withTiming(7, { duration: 60 }), withTiming(0, { duration: 50 }),
      );
  }, [state, scale, shift]);

  const anim = useAnimatedStyle(() => ({
    transform: [{ translateX: shift.value }, { scale: scale.value }, { translateY: press.value * 3 }],
    borderBottomWidth: 4 - press.value * 2,
  }));

  const pal = {
    idle: [colors.surface, colors.border, colors.onSurface],
    selected: [colors.brandTertiary, colors.brandPrimary, colors.brandPrimary],
    correct: [colors.successSoft, colors.success, colors.successDeep],
    wrong: [colors.errorSoft, colors.error, colors.error],
    missed: [colors.surface, colors.success, colors.successDeep],
  }[state];
  const letter = String.fromCharCode(65 + index);

  return (
    <Animated.View entering={FadeInDown.delay(80 + index * 70).springify().damping(16)}>
      <Pressable
        testID={`quiz-option-${index}`}
        onPress={onPress}
        disabled={locked}
        onPressIn={() => { if (!locked) press.value = withTiming(1, { duration: 60 }); }}
        onPressOut={() => { press.value = withSpring(0, { damping: 12 }); }}
      >
        <Animated.View style={[styles.opt, { backgroundColor: pal[0], borderColor: pal[1] }, anim]}>
          <View style={[styles.mark, { borderRadius: multiple ? 8 : 16, borderColor: pal[1], backgroundColor: state === "idle" ? colors.surface : pal[1] }]}>
            {state === "idle" ? (
              <Text style={styles.letter}>{letter}</Text>
            ) : (
              <Animated.View key={state} entering={ZoomIn.springify().damping(10)}>
                <Icon name={state === "wrong" ? "close" : "check"} size={18} color={colors.onBrandPrimary} />
              </Animated.View>
            )}
          </View>
          <Text style={[styles.text, { color: pal[2] }]}>{text}</Text>
          {state === "missed" ? <Text style={styles.missed}>Oubliée</Text> : null}
        </Animated.View>
      </Pressable>
    </Animated.View>
  );
}

/** Progress bar that glides to its new value. */
export function AnimatedProgress({ value, testID }: { value: number; testID?: string }) {
  const { colors } = useTheme();
  const w = useSharedValue(value);
  useEffect(() => { w.value = withSpring(value, { damping: 16, stiffness: 120 }); }, [value, w]);
  const anim = useAnimatedStyle(() => ({ width: `${Math.max(0, Math.min(100, w.value))}%` }));
  return (
    <View testID={testID} style={{ flex: 1, height: 16, borderRadius: radius.pill, backgroundColor: colors.surfaceTertiary, overflow: "hidden" }}>
      <Animated.View style={[{ height: 16, borderRadius: radius.pill, backgroundColor: colors.success }, anim]}>
        <View style={{ height: 4, marginTop: 3, marginHorizontal: 8, borderRadius: 2, backgroundColor: colors.surface, opacity: 0.35 }} />
      </Animated.View>
    </View>
  );
}

/** Score pill that pulses every time it increases. */
export function ScorePill({ value }: { value: number }) {
  const { colors } = useTheme();
  const styles = useStyles();
  const s = useSharedValue(1);
  useEffect(() => {
    if (value > 0) s.value = withSequence(withTiming(1.35, { duration: 120 }), withSpring(1, { damping: 5 }));
  }, [value, s]);
  const anim = useAnimatedStyle(() => ({ transform: [{ scale: s.value }] }));
  return (
    <Animated.View style={[styles.score, anim]} testID="quiz-score">
      <Icon name="check-circle" size={20} color={colors.success} />
      <Text style={styles.scoreText}>{value}</Text>
    </Animated.View>
  );
}

const useStyles = makeStyles((colors) => ({
  opt: { flexDirection: "row", alignItems: "center", gap: spacing.md, minHeight: 60, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2 },
  mark: { width: 32, height: 32, borderWidth: 2, alignItems: "center", justifyContent: "center" },
  letter: { fontFamily: fonts.display, fontWeight: "700", fontSize: 15, color: colors.muted },
  text: { flex: 1, fontFamily: fonts.text, fontWeight: "700", fontSize: 16, lineHeight: 22 },
  missed: { fontFamily: fonts.text, fontWeight: "800", fontSize: 12, color: colors.successDeep, textTransform: "uppercase" },
  score: { flexDirection: "row", alignItems: "center", gap: 4, minWidth: 44 },
  scoreText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 18, color: colors.successDeep },
}));
