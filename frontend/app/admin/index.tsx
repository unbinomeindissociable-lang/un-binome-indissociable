import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, Text, TextInput, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api, User } from "@/src/api";
import { AdminContentList } from "@/src/components/admin-content-list";
import { Avatar, Badge, Container, ScreenHeader, StateView } from "@/src/components/ui";
import { formatDate, statutLabel } from "@/src/constants";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

type Overview = { users: number; attempts: number; counts: Record<string, number> };

export default function AdminHome() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const [tab, setTab] = useState<"content" | "users">("content");
  const [search, setSearch] = useState("");
  const ov = useQuery({ queryKey: ["admin", "overview"], queryFn: () => api<Overview>("/admin/overview") });
  const users = useQuery({ queryKey: ["admin", "users", search], enabled: tab === "users", queryFn: () => api<(User & { attempts: number; created_at: string })[]>(`/admin/users?search=${encodeURIComponent(search)}`) });

  return (
    <View style={styles.root} testID="admin-screen">
      <ScreenHeader title="Administration" subtitle="Tableau de bord" onBack={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)/profile"))} />
      <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled" contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <View style={styles.kpis}>
            {[
              ["Utilisateurs", ov.data?.users],
              ["Cours", ov.data?.counts.courses],
              ["Questions", ov.data?.counts.questions],
              ["Exercices", ov.data?.attempts],
            ].map(([l, v]) => (
              <View key={l as string} style={styles.kpi} testID={`admin-kpi-${l}`}>
                <Text style={styles.kpiV}>{v ?? "–"}</Text>
                <Text style={styles.kpiL} numberOfLines={1} adjustsFontSizeToFit>{l}</Text>
              </View>
            ))}
          </View>

          <View style={styles.seg}>
            {(["content", "users"] as const).map((t) => (
              <Pressable key={t} testID={`admin-tab-${t}`} onPress={() => setTab(t)} style={[styles.segBtn, tab === t && styles.segOn]}>
                <Text style={[styles.segText, tab === t && { color: colors.onBrandPrimary }]}>{t === "content" ? "Contenus" : "Utilisateurs"}</Text>
              </Pressable>
            ))}
          </View>

          {tab === "content" ? (
            <>
              <Text style={styles.hint}>Spécialités → Thèmes → Chapitres → Sous-chapitres → Cours → Questions. Touchez un élément pour gérer son contenu.</Text>
              <AdminContentList kind="specialties" />
            </>
          ) : (
            <>
              <TextInput testID="admin-users-search" value={search} onChangeText={setSearch} placeholder="Rechercher (email, pseudo)" placeholderTextColor={colors.muted} style={styles.search} autoCapitalize="none" />
              <StateView loading={users.isLoading} error={users.error} onRetry={users.refetch} empty={!!users.data && users.data.length === 0} emptyText="Aucun utilisateur." />
              {(users.data ?? []).map((u) => (
                <View key={u.id} style={styles.user} testID={`admin-user-${u.id}`}>
                  <Avatar name={u.avatar} size={44} />
                  <View style={{ flex: 1 }}>
                    <Text style={styles.uName}>{u.pseudo}</Text>
                    <Text style={styles.uMeta} numberOfLines={1}>{u.email}</Text>
                    <Text style={styles.uMeta}>{statutLabel(u.statut)} · {u.attempts} exercice(s){u.created_at ? ` · ${formatDate(u.created_at)}` : ""}</Text>
                  </View>
                  {u.role === "admin" ? <Badge label="Admin" tone="error" /> : null}
                </View>
              ))}
            </>
          )}
        </Container>
      </KeyboardAwareScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surfaceSecondary },
  kpis: { flexDirection: "row", gap: spacing.sm },
  kpi: { flex: 1, padding: spacing.md, borderRadius: radius.md, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border },
  kpiV: { fontFamily: fonts.display, fontWeight: "700", fontSize: 22, color: colors.brandPrimary },
  kpiL: { fontFamily: fonts.text, fontWeight: "700", fontSize: 11, color: colors.muted },
  seg: { flexDirection: "row", backgroundColor: colors.surfaceTertiary, borderRadius: radius.md, padding: 4 },
  segBtn: { flex: 1, height: 44, borderRadius: radius.sm + 4, alignItems: "center", justifyContent: "center" },
  segOn: { backgroundColor: colors.brandPrimary },
  segText: { fontFamily: fonts.text, fontWeight: "800", fontSize: 14, color: colors.onSurfaceTertiary },
  hint: { fontFamily: fonts.text, fontSize: 13, lineHeight: 19, color: colors.muted },
  search: { minHeight: 48, borderRadius: radius.md, borderWidth: 1, borderColor: colors.border, backgroundColor: colors.surface, paddingHorizontal: spacing.lg, fontFamily: fonts.text, fontSize: 15, color: colors.onSurface },
  user: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.md, borderRadius: radius.md, backgroundColor: colors.surface, borderWidth: 1, borderColor: colors.border },
  uName: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface },
  uMeta: { fontFamily: fonts.text, fontSize: 12, color: colors.muted },
}));
