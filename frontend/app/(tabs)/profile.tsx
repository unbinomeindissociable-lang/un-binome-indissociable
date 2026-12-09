import { useQuery, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useEffect, useState } from "react";
import { Pressable, ScrollView, Text, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, User } from "@/src/api";
import { useAuth } from "@/src/auth";
import { Field, FormError } from "@/src/components/field";
import { Avatar, Button, Container, Icon } from "@/src/components/ui";
import { AVATARS, STATUTS, statutLabel } from "@/src/constants";
import { usesNativeTabs } from "@/src/navigation";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";
import type { HistoryItem, Stats } from "./index";
import { HistoryRow } from "./stats";

export default function Profile() {
  const { user, setUser, logout } = useAuth();
  const router = useRouter();
  const qc = useQueryClient();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const bottomChrome = usesNativeTabs ? insets.bottom : 0;
  const [pseudo, setPseudo] = useState(user?.pseudo ?? "");
  const [statut, setStatut] = useState(user?.statut ?? "autre");
  const [avatar, setAvatar] = useState(user?.avatar ?? "shield-account");
  const [msg, setMsg] = useState<{ ok: boolean; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const stats = useQuery({ queryKey: ["me", "stats"], queryFn: () => api<Stats>("/me/stats") });
  const history = useQuery({ queryKey: ["me", "history", 5], queryFn: () => api<HistoryItem[]>("/me/history?limit=5") });

  useEffect(() => {
    if (!user) return;
    setPseudo(user.pseudo);
    setStatut(user.statut);
    setAvatar(user.avatar);
  }, [user]);
  useEffect(() => { setMsg(null); }, [pseudo, statut, avatar]);
  const dirty = user && (pseudo !== user.pseudo || statut !== user.statut || avatar !== user.avatar);

  const save = async () => {
    if (pseudo.trim().length < 2) return setMsg({ ok: false, text: "Le pseudonyme doit contenir au moins 2 caractères." });
    setBusy(true);
    try {
      const u = await api<User>("/me/profile", { method: "PATCH", body: { pseudo: pseudo.trim(), statut, avatar } });
      setUser(u);
      qc.invalidateQueries({ queryKey: ["admin"] });
      setMsg({ ok: true, text: "Profil enregistré." });
    } catch (e) {
      setMsg({ ok: false, text: (e as Error).message });
    } finally {
      setBusy(false);
    }
  };

  if (!user) return null;
  const s = stats.data;

  return (
    <View style={styles.root} testID="profile-screen">
      <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled" contentContainerStyle={{ paddingBottom: bottomChrome + spacing.xl }}>
        <View style={[styles.top, { paddingTop: insets.top + spacing.xl }]}>
          <Container style={{ alignItems: "center", gap: spacing.sm }}>
            <Avatar name={avatar} size={96} />
            <Text style={styles.name} testID="profile-pseudo">{user.pseudo}</Text>
            <Text style={styles.statut}>{statutLabel(user.statut)} · {user.email}</Text>
            {user.role === "admin" ? (
              <Pressable testID="profile-admin-button" onPress={() => router.push("/admin")} style={styles.adminBtn}>
                <Icon name="shield-crown" size={18} color={colors.onBrandSecondary} />
                <Text style={styles.adminText}>Administration</Text>
              </Pressable>
            ) : null}
          </Container>
        </View>

        <Container style={{ padding: spacing.lg, gap: spacing.lg }}>
          <View style={styles.kpis}>
            <Mini label="Progression" value={`${s?.courses_completed ?? 0} cours`} />
            <Mini label="Réussite" value={`${s?.accuracy ?? 0}%`} />
            <Mini label="Série" value={`${s?.streak_days ?? 0} j`} />
          </View>

          <Text style={styles.section}>Mon avatar</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.sm }}>
            {AVATARS.map((a) => (
              <Pressable key={a} testID={`avatar-option-${a}`} onPress={() => setAvatar(a)} style={[styles.av, a === avatar && styles.avOn]}>
                <Icon name={a} size={28} color={a === avatar ? colors.brandPrimary : colors.muted} />
              </Pressable>
            ))}
          </ScrollView>

          <Field label="Pseudonyme" value={pseudo} onChangeText={setPseudo} maxLength={30} testID="profile-pseudo-input" />

          <Text style={styles.section}>Mon statut</Text>
          <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: spacing.sm }}>
            {STATUTS.map((o) => (
              <Pressable key={o.value} testID={`profile-statut-${o.value}`} onPress={() => setStatut(o.value)} style={[styles.chip, o.value === statut && styles.chipOn]}>
                <Text style={[styles.chipText, o.value === statut && { color: colors.brandPrimary }]}>{o.label}</Text>
              </Pressable>
            ))}
          </ScrollView>

          {msg ? (msg.ok ? <Text style={styles.ok} testID="profile-success">{msg.text}</Text> : <FormError message={msg.text} />) : null}
          <Button label="Enregistrer" onPress={save} loading={busy} disabled={!dirty} testID="profile-save-button" />

          <Text style={styles.section}>Historique récent</Text>
          {(history.data ?? []).length === 0 ? (
            <Text style={styles.muted}>Aucun exercice réalisé pour le moment.</Text>
          ) : (
            history.data!.map((h) => <HistoryRow key={h.id} item={h} onPress={() => router.push(`/results/${h.id}`)} />)
          )}

          <Button label="Se déconnecter" variant="outline" icon="logout" onPress={async () => { await logout(); router.replace("/"); }} testID="profile-logout-button" style={{ marginTop: spacing.lg }} />
        </Container>
      </KeyboardAwareScrollView>
    </View>
  );
}

function Mini({ label, value }: { label: string; value: string }) {
  const styles = useStyles();
  return (
    <View style={styles.mini}>
      <Text style={styles.miniValue}>{value}</Text>
      <Text style={styles.miniLabel}>{label}</Text>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  top: { backgroundColor: colors.brandTertiary, paddingBottom: spacing.xl, paddingHorizontal: spacing.lg },
  name: { fontFamily: fonts.display, fontWeight: "700", fontSize: 26, color: colors.onSurface },
  statut: { fontFamily: fonts.text, fontSize: 13, color: colors.muted, textAlign: "center" },
  adminBtn: { flexDirection: "row", gap: spacing.xs, alignItems: "center", backgroundColor: colors.brandSecondary, paddingHorizontal: spacing.lg, height: 40, borderRadius: radius.pill, marginTop: spacing.sm },
  adminText: { fontFamily: fonts.text, fontWeight: "800", color: colors.onBrandSecondary },
  kpis: { flexDirection: "row", gap: spacing.sm },
  mini: { flex: 1, padding: spacing.md, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border, alignItems: "center" },
  miniValue: { fontFamily: fonts.display, fontWeight: "700", fontSize: 18, color: colors.onSurface },
  miniLabel: { fontFamily: fonts.text, fontSize: 12, fontWeight: "700", color: colors.muted },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 18, color: colors.onSurface },
  av: { width: 56, height: 56, flexShrink: 0, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border, alignItems: "center", justifyContent: "center", backgroundColor: colors.surfaceSecondary },
  avOn: { borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary },
  chip: { height: 36, flexShrink: 0, paddingHorizontal: spacing.md, borderRadius: radius.pill, borderWidth: 2, borderColor: colors.border, justifyContent: "center" },
  chipOn: { borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary },
  chipText: { fontFamily: fonts.text, fontWeight: "700", fontSize: 13, color: colors.onSurfaceSecondary },
  ok: { fontFamily: fonts.text, fontWeight: "700", color: colors.successDeep, backgroundColor: colors.successSoft, padding: spacing.md, borderRadius: radius.sm, overflow: "hidden" },
  muted: { fontFamily: fonts.text, fontSize: 14, color: colors.muted },
}));
