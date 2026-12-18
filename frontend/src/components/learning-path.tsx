import { useEffect, useMemo } from "react";
import { Pressable, Text, View } from "react-native";
import Animated, { useAnimatedStyle, useSharedValue, withDelay, withSequence, withSpring, withTiming, ZoomIn } from "react-native-reanimated";
import Svg, { Path } from "react-native-svg";

import { Icon, IconName } from "@/src/components/ui";
import { VsavIcon } from "@/src/components/illustrations";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type PathCourse = { id: string; title: string; done: boolean };
export type PathChapter = { id: string; title: string; total: number; done: number; next_course_id: string | null; courses: PathCourse[] };
export type PathLevel = { theme_id: string; short: string; title: string; unlocked: boolean; validated: boolean; best_exam: number; chapters: PathChapter[] };

type Node = { key: string; x: number; y: number; state: "done" | "current" | "open"; icon: IconName; label: string; onPress: () => void; exam?: boolean };

const NODE = 64;
const LABEL_W = 124;
const STEP = 100;
const HEADER = 56;
const OFFSETS = [0, 0.55, 0.8, 0.55, 0, -0.55, -0.8, -0.55];

/** Duolingo-like winding path inside one level: one dot per course in order, then the validation exam.
 *  A VSAV drives from dot to dot and stops on the current course. */
export function LearningPath({ level, width, onCourse, onExam, onCurrentY }: {
  level: PathLevel; width: number; onCourse: (courseId: string) => void; onExam: () => void; onCurrentY?: (y: number) => void;
}) {
  const styles = useStyles();
  const { colors } = useTheme();
  const amp = Math.min(110, width / 2 - NODE);
  const cx = width / 2;

  const { nodes, headers, height, currentIndex } = useMemo(() => {
    const nodes: Node[] = [];
    const headers: { y: number; title: string; key: string }[] = [];
    let y = 0;
    let k = 0;
    let current = -1;
    const push = (n: Omit<Node, "x" | "y" | "state">, done: boolean) => {
      let state: Node["state"] = done ? "done" : "open";
      if (!done && current < 0) { state = "current"; current = nodes.length; }
      nodes.push({ ...n, x: cx + OFFSETS[k % OFFSETS.length] * amp, y: y + NODE / 2, state });
      k += 1;
      y += STEP;
    };
    level.chapters.forEach((c) => {
      headers.push({ y, title: c.title, key: c.id });
      y += HEADER + spacing.md;
      c.courses.forEach((co) => push({ key: co.id, icon: "book-open-variant", label: co.title, onPress: () => onCourse(co.id) }, co.done));
    });
    push({ key: "exam", icon: "trophy", label: `Validation ${level.short}`, exam: true, onPress: onExam }, level.validated);
    if (current < 0) current = nodes.length - 1;
    return { nodes, headers, height: y, currentIndex: current };
  }, [level, cx, amp, onCourse, onExam]);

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

  const tx = useSharedValue(0);
  const ty = useSharedValue(0);
  const bob = useSharedValue(0);
  useEffect(() => {
    if (!nodes.length) return;
    onCurrentY?.(nodes[currentIndex].y);
    const pos = (n: Node) => ({ x: n.x + (n.x > cx ? -NODE / 2 - 92 : NODE / 2 + 8), y: n.y - 30 });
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

      {headers.map((h) => (
        <View key={h.key} style={[styles.header, { top: h.y }]}>
          <Icon name="bookmark-multiple" size={18} color={colors.onBrandPrimary} />
          <Text style={styles.hTitle} numberOfLines={2}>{h.title}</Text>
        </View>
      ))}

      {nodes.map((n, i) => (
        <Animated.View key={n.key} entering={ZoomIn.delay(Math.min(i, 12) * 40)} style={[styles.nodeWrap, { left: n.x - LABEL_W / 2, top: n.y - NODE / 2 }]}>
          <Pressable
            testID={`path-node-${i}`}
            accessibilityLabel={n.label}
            onPress={n.onPress}
            style={({ pressed }) => [styles.node, styles[n.state], n.exam && styles.exam, pressed && { transform: [{ translateY: 4 }], borderBottomWidth: 2 }]}
          >
            <Icon name={n.state === "done" ? "check-bold" : n.icon} size={28} color={n.state === "done" ? colors.onSuccess : colors.onBrandSecondary} />
          </Pressable>
          <Text style={styles.label} numberOfLines={2}>{n.label}</Text>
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
  header: { position: "absolute", left: 0, right: 0, height: HEADER, flexDirection: "row", alignItems: "center", gap: spacing.sm, paddingHorizontal: spacing.lg, borderRadius: radius.md, backgroundColor: colors.brandPrimary, borderBottomWidth: 4, borderBottomColor: colors.brandPrimaryDeep },
  hTitle: { flex: 1, fontFamily: fonts.display, fontWeight: "600", fontSize: 15, lineHeight: 19, color: colors.onBrandPrimary },
  nodeWrap: { position: "absolute", width: LABEL_W, alignItems: "center" },
  node: { width: NODE, height: NODE, borderRadius: NODE / 2, alignItems: "center", justifyContent: "center", borderBottomWidth: 6 },
  done: { backgroundColor: colors.success, borderBottomColor: colors.successDeep },
  current: { backgroundColor: colors.brandSecondary, borderBottomColor: colors.brandSecondaryDeep, borderWidth: 4, borderColor: colors.brandTertiary },
  open: { backgroundColor: colors.brandPrimary, borderBottomColor: colors.brandPrimaryDeep },
  exam: { borderRadius: radius.md },
  label: { width: LABEL_W, marginTop: 4, textAlign: "center", fontFamily: fonts.text, fontWeight: "800", fontSize: 11, color: colors.onSurfaceSecondary },
  truck: { position: "absolute", top: 0, left: 0 },
}));
