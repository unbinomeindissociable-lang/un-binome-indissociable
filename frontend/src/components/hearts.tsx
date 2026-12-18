import { useQuery } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { Pressable, Text, View } from "react-native";
import Animated, { FadeIn, FadeOut } from "react-native-reanimated";

import { api } from "@/src/api";
import { Button, Icon } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

export type Hearts = { hearts: number; max: number; next_in: number | null; regen_seconds: number };

export const fmtWait = (s: number) => {
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  return h ? `${h} h ${String(m).padStart(2, "0")} min` : `${m} min ${String(sec).padStart(2, "0")} s`;
};

/** Live countdown from a server "seconds left" value (timestamp based on the server, so it survives app restarts). */
export function useCountdown(seconds: number | null | undefined, onZero?: () => void) {
  const [end, setEnd] = useState<number | null>(null);
  const [left, setLeft] = useState<number | null>(null);
  useEffect(() => {
    setEnd(seconds == null ? null : Date.now() + seconds * 1000);
  }, [seconds]);
  useEffect(() => {
    if (end == null) { setLeft(null); return; }
    const tick = () => {
      const l = Math.max(0, Math.round((end - Date.now()) / 1000));
      setLeft(l);
      if (l === 0) onZero?.();
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [end]); // eslint-disable-line react-hooks/exhaustive-deps
  return left;
}

export function useHearts() {
  return useQuery({ queryKey: ["me", "hearts"], queryFn: () => api<Hearts>("/me/hearts") });
}

/** Header pill: 5 hearts; tap to see the time before the next heart. */
export function HeartsPill() {
  const styles = useStyles();
  const { colors } = useTheme();
  const h = useHearts();
  const [open, setOpen] = useState(false);
  const left = useCountdown(h.data?.next_in, () => h.refetch());
  const n = h.data?.hearts ?? 5;
  return (
    <View>
      <Pressable onPress={() => setOpen((o) => !o)} style={styles.pill} testID="hearts-pill" accessibilityLabel={`${n} cœurs`}>
        <Icon name="heart" size={18} color={colors.brandSecondary} />
        <Text style={styles.pillText} testID="hearts-count">{n}</Text>
      </Pressable>
      {open ? (
        <Animated.View entering={FadeIn} exiting={FadeOut} style={styles.pop} testID="hearts-popover">
          <View style={styles.row}>
            {Array.from({ length: h.data?.max ?? 5 }).map((_, i) => (
              <Icon key={i} name={i < n ? "heart" : "heart-outline"} size={22} color={i < n ? colors.brandSecondary : colors.muted} />
            ))}
          </View>
          <Text style={styles.popText} testID="hearts-next">
            {left == null ? "Tous vos cœurs sont pleins." : `Prochain cœur dans ${fmtWait(left)}`}
          </Text>
          <Text style={styles.popHint}>Chaque épreuve du parcours engage 1 cœur, rendu si vous obtenez ≥ 80 %. +1 cœur toutes les 2 h.</Text>
        </Animated.View>
      ) : null}
    </View>
  );
}

/** Shown when a path test cannot start because the learner has 0 hearts. */
export function NoHearts({ nextIn, onRetry }: { nextIn: number | null | undefined; onRetry: () => void }) {
  const styles = useStyles();
  const { colors } = useTheme();
  const left = useCountdown(nextIn);
  return (
    <View style={styles.block} testID="no-hearts">
      <Icon name="heart-broken" size={56} color={colors.brandSecondary} />
      <Text style={styles.blockTitle}>Plus de cœurs</Text>
      <Text style={styles.blockText}>Vous ne pouvez pas lancer d’épreuve du parcours pour le moment.</Text>
      <Text style={styles.blockTimer} testID="no-hearts-timer">{left == null ? "…" : `Prochain cœur dans ${fmtWait(left)}`}</Text>
      <Text style={styles.blockText}>En attendant, révisez librement dans l’onglet Cours.</Text>
      {left === 0 ? <Button label="Réessayer" onPress={onRetry} testID="no-hearts-retry" /> : null}
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  pill: { flexDirection: "row", alignItems: "center", gap: 4, paddingHorizontal: spacing.md, height: 44, borderRadius: radius.pill, backgroundColor: colors.errorSoft },
  pillText: { fontFamily: fonts.display, fontWeight: "700", fontSize: 16, color: colors.brandSecondary },
  pop: { position: "absolute", top: 50, right: 0, width: 250, zIndex: 20, padding: spacing.md, gap: spacing.sm, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border, backgroundColor: colors.surface },
  row: { flexDirection: "row", gap: 4 },
  popText: { fontFamily: fonts.display, fontWeight: "600", fontSize: 15, color: colors.onSurface },
  popHint: { fontFamily: fonts.text, fontSize: 12, color: colors.muted },
  block: { alignItems: "center", gap: spacing.md, padding: spacing.xl },
  blockTitle: { fontFamily: fonts.display, fontWeight: "700", fontSize: 22, color: colors.onSurface },
  blockText: { fontFamily: fonts.text, fontSize: 15, textAlign: "center", color: colors.onSurfaceSecondary },
  blockTimer: { fontFamily: fonts.display, fontWeight: "700", fontSize: 20, color: colors.brandSecondary },
}));
