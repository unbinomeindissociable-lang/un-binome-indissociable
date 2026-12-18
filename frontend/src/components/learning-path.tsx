import { useEffect, useMemo } from "react";
import { Pressable, Text, View } from "react-native";
import Animated, { useAnimatedStyle, useSharedValue, withDelay, withSequence, withSpring, withTiming, ZoomIn } from "react-native-reanimated";
import Svg, { Path } from "react-native-svg";

import { Icon, IconName } from "@/src/components/ui";
import { VsavIcon } from "@/src/components/illustrations";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type PathLevel = {
  theme_id: string; short: string; title: string; unlocked: boolean; validated: boolean; best_exam: number;
  chapters: { id: string; title: string; total: number; done: number; next_course_id: string | null }[];
};

type Node = { key: string; x: number; y: number; state: "done" | "current" | "open" | "locked"; icon: IconName; label: string; onPress: () => void; exam?: boolean };

const NODE = 68;
const STEP = 104;
const HEADER = 104;
const OFFSETS = [0, 0.55, 0.8, 0.55, 0, -0.55, -0.8, -0.55];

/** Duolingo-like winding path: chapter dots then a validation exam per level; a VSAV drives to the current dot. */
export function LearningPath({ levels, width, passPercent, onChapter, onExam, onLocked, onCurrentY }: {
  levels: PathLevel[]; width: number; passPercent: number;
  onChapter: (courseId: string) => void; onExam: (themeId: string) => void; onLocked: (short: string) => void;
  onCurrentY?: (y: number) => void;
}) {
  const styles = useStyles();
  const { colors } = useTheme();
  const amp = Math.min(110, width / 2 - NODE);
  const cx = width / 2;

  const { nodes, headers, height, currentIndex } = useMemo(() => {
    const nodes: Node[] = [];
    const headers: { y: number; level: PathLevel; prev?: string }[] = [];
    let y = 0;
    let k = 0;
    let current = -1;
    levels.forEach((l, li) => {
      headers.push({ y, level: l, prev: levels[li - 1]?.short });
      y += HEADER + spacing.lg;
      const items = [
        ...l.chapters.map((c) => ({ key: c.id, done: c.total > 0 && c.done >= c.total, icon: "book-open-variant" as IconName, label: c.title, exam: false,
          onPress: () => (l.unlocked ? c.next_course_id && onChapter(c.next_course_id) : onLocked(l.short)) })),
        { key: `exam-${l.theme_id}`, done: l.validated, icon: "trophy" as IconName, label: `Validation ${l.short}`, exam: true,
          onPress: () => (l.unlocked ? onExam(l.theme_id) : onLocked(l.short)) },
      ];
      items.forEach((it) => {
        let state: Node["state"] = !l.unlocked ? "locked" : it.done ? "done" : "open";
        if (state === "open" && current < 0 && !l.validated) { state = "current"; current = nodes.length; }
        nodes.push({ ...it, x: cx + OFFSETS[k % OFFSETS.length] * amp, y: y + NODE / 2, state });
        k += 1;
        y += STEP;
      });
      y += spacing.md;
    });
    if (current < 0) for (let i = nodes.length - 1; i >= 0 && current < 0; i--) if (nodes[i].state === "done") current = i;
    current = Math.max(0, current);
    return { nodes, headers, height: y, currentIndex: current };
  }, [levels, cx, amp, onChapter, onExam, onLocked]);

  const road = useMemo(() => {
    if (nodes.length < 2) return "";
    let d = `M${nodes[0].x} ${nodes[0].y}`;
    for (let i = 1; i < nodes.length; i++) {
      const a = nodes[i - 1], b = nodes[i];
      const my = (a.y + b.y) / 2;
      d += ` C${a.x} ${my} ${b.x} ${my} ${b.x} ${b.y}`;
    }
    return d;
  }, [nodes]);

  // truck drives from a few dots behind up to the current dot, then bounces gently
  const tx = useSharedValue(0);
  const ty = useSharedValue(0);
  const bob = useSharedValue(0);
  useEffect(() => {
    if (!nodes.length) return;
    onCurrentY?.(nodes[currentIndex].y);
    const pos = (n: Node) => ({ x: n.x + (n.x > cx ? -NODE - 40 : NODE / 2 + 6), y: n.y - 30 });
    const from = Math.max(0, currentIndex - 3);
    const start = pos(nodes[from]);
    tx.value = start.x;
    ty.value = start.y;
    const steps = nodes.slice(from + 1, currentIndex + 1).map(pos);
    if (steps.length) {
      tx.value = withDelay(400, withSequence(...steps.map((p) => withTiming(p.x, { duration: 650 }))));
      ty.value = withDelay(400, withSequence(...steps.map((p) => withTiming(p.y, { duration: 650 }))));
    }
    bob.value = withDelay(400 + steps.length * 650, withSequence(withSpring(-8), withSpring(0)));
  }, [nodes, currentIndex, cx, tx, ty, bob, onCurrentY]);
  const truck = useAnimatedStyle(() => ({ transform: [{ translateX: tx.value }, { translateY: ty.value + bob.value }] }));

  return (
    <View style={{ width, height }} testID="learning-path">
      <Svg width={width} height={height} style={styles.abs}>
        <Path d={road} stroke={colors.surfaceTertiary} strokeWidth={14} fill="none" strokeLinecap="round" />
        <Path d={road} stroke={colors.surface} strokeWidth={2} strokeDasharray="10 12" fill="none" />
      </Svg>

      {headers.map(({ y, level, prev }) => (
        <View key={level.theme_id} style={[styles.header, { top: y }, !level.unlocked && styles.headerLocked, level.validated && styles.headerDone]} testID={`path-level-${level.short.replace(" ", "")}`}>
          <View style={{ flex: 1 }}>
            <Text style={[styles.hKicker, !level.unlocked && styles.lockedText]}>
              {level.validated ? "NIVEAU VALIDÉ" : level.unlocked ? `NIVEAU · VALIDATION ≥ ${passPercent} %` : "VERROUILLÉ"}
            </Text>
            <Text style={[styles.hTitle, !level.unlocked && styles.lockedText]} numberOfLines={2} adjustsFontSizeToFit>{level.title}</Text>
            {!level.unlocked && prev ? <Text style={styles.hHint}>Validez d’abord le {prev}</Text> : null}
            {level.unlocked && !level.validated && level.best_exam ? <Text style={styles.hHintOn}>Meilleur examen : {level.best_exam} %</Text> : null}
          </View>
          <Icon name={level.validated ? "check-decagram" : level.unlocked ? "flag-checkered" : "lock"} size={28} color={level.unlocked ? colors.onBrandPrimary : colors.muted} />
        </View>
      ))}

      {nodes.map((n, i) => (
        <Animated.View key={n.key} entering={ZoomIn.delay(Math.min(i, 12) * 40)} style={[styles.nodeWrap, { left: n.x - NODE / 2, top: n.y - NODE / 2 }]}>
          <Pressable
            testID={`path-node-${i}`}
            accessibilityLabel={n.label}
            onPress={n.onPress}
            style={({ pressed }) => [styles.node, styles[n.state], n.exam && styles.exam, pressed && { transform: [{ translateY: 4 }], borderBottomWidth: 2 }]}
          >
            <Icon
              name={n.state === "locked" ? "lock" : n.state === "done" ? "check-bold" : n.icon}
              size={30}
              color={n.state === "locked" ? colors.muted : n.state === "done" ? colors.onSuccess : colors.onBrandSecondary}
            />
          </Pressable>
          <Text style={[styles.label, n.state === "locked" && styles.lockedText]} numberOfLines={2}>{n.label}</Text>
        </Animated.View>
      ))}

      {nodes.length ? (
        <Animated.View style={[styles.truck, truck]} pointerEvents="none" testID="path-truck">
          <VsavIcon width={84} />
        </Animated.View>
      ) : null}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  abs: { position: "absolute", top: 0, left: 0 },
  header: { position: "absolute", left: 0, right: 0, height: HEADER, flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, backgroundColor: colors.brandSecondary, borderBottomWidth: 4, borderBottomColor: colors.brandSecondaryDeep },
  headerLocked: { backgroundColor: colors.surfaceTertiary, borderBottomColor: colors.borderStrong },
  headerDone: { backgroundColor: colors.success, borderBottomColor: colors.successDeep },
  hKicker: { fontFamily: fonts.text, fontWeight: "800", fontSize: 11, letterSpacing: 1, color: colors.onBrandSecondary, opacity: 0.85 },
  hTitle: { fontFamily: fonts.display, fontWeight: "600", fontSize: 16, lineHeight: 20, color: colors.onBrandSecondary },
  hHint: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.muted },
  hHintOn: { fontFamily: fonts.text, fontWeight: "700", fontSize: 12, color: colors.onBrandSecondary },
  lockedText: { color: colors.muted },
  nodeWrap: { position: "absolute", width: NODE, alignItems: "center" },
  node: { width: NODE, height: NODE, borderRadius: NODE / 2, alignItems: "center", justifyContent: "center", borderBottomWidth: 6 },
  done: { backgroundColor: colors.success, borderBottomColor: colors.successDeep },
  current: { backgroundColor: colors.brandSecondary, borderBottomColor: colors.brandSecondaryDeep, borderWidth: 4, borderColor: colors.brandTertiary },
  open: { backgroundColor: colors.brandPrimary, borderBottomColor: colors.brandPrimaryDeep },
  locked: { backgroundColor: colors.surfaceTertiary, borderBottomColor: colors.borderStrong },
  exam: { borderRadius: radius.md },
  label: { width: 120, marginTop: 4, textAlign: "center", fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.onSurfaceSecondary },
  truck: { position: "absolute", top: 0, left: 0 },
}));
