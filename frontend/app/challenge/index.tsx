import { useQuery } from "@tanstack/react-query";
import { useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { api } from "@/src/api";
import { Field, FormError } from "@/src/components/field";
import { Button, Container, Icon, ScreenHeader } from "@/src/components/ui";
import { fonts, makeStyles, radius, spacing, useTheme } from "@/src/theme";

/** Join a challenge by code and list the challenges the user took part in. */
export default function ChallengesHome() {
  const router = useRouter();
  const insets = useSafeAreaInsets();
  const { colors } = useTheme();
  const styles = useStyles();
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const mine = useQuery({ queryKey: ["me", "challenges"], queryFn: () => api<{ code: string; title: string; creator_pseudo: string; players: number }[]>("/me/challenges") });

  const join = async () => {
    const c = code.trim().toUpperCase();
    if (c.length < 4) return setError("Entrez le code reçu de votre binôme.");
    setBusy(true);
    setError(null);
    try {
      await api(`/challenges/${c}`);
      router.push(`/challenge/${c}`);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.root} testID="challenges-screen">
      <ScreenHeader title="Défis Binôme" onBack={() => (router.canGoBack() ? router.back() : router.replace("/(tabs)"))} />
      <KeyboardAwareScrollView bottomOffset={24} keyboardShouldPersistTaps="handled" contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }}>
        <Container style={{ gap: spacing.lg }}>
          <Text style={styles.sub}>Terminez un QCM puis touchez « Défier un binôme » pour envoyer un défi. Vous avez reçu un code ? Entrez-le ici.</Text>
          <Field label="Code du défi" value={code} onChangeText={setCode} autoCapitalize="characters" maxLength={8} placeholder="EX : K7QM2P" testID="challenge-code-input" onSubmitEditing={join} />
          <FormError message={error} testID="challenge-join-error" />
          <Button label="Rejoindre le défi" variant="secondary" icon="sword-cross" onPress={join} loading={busy} testID="challenge-join-button" />
          <Text style={styles.section}>Mes défis</Text>
          {(mine.data ?? []).length === 0 ? <Text style={styles.sub}>Aucun défi pour l’instant.</Text> : null}
          {(mine.data ?? []).map((c) => (
            <Pressable key={c.code} testID={`my-challenge-${c.code}`} onPress={() => router.push(`/challenge/${c.code}`)} style={({ pressed }) => [styles.row, pressed && { opacity: 0.8 }]}>
              <Icon name="sword-cross" size={22} color={colors.brandSecondary} />
              <View style={{ flex: 1 }}>
                <Text style={styles.title} numberOfLines={1}>{c.title}</Text>
                <Text style={styles.meta}>{c.code} · par {c.creator_pseudo} · {c.players} joueur{c.players > 1 ? "s" : ""}</Text>
              </View>
              <Icon name="chevron-right" size={22} color={colors.muted} />
            </Pressable>
          ))}
        </Container>
      </KeyboardAwareScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  sub: { fontFamily: fonts.text, fontSize: 14, lineHeight: 20, color: colors.muted },
  section: { fontFamily: fonts.display, fontWeight: "600", fontSize: 20, color: colors.onSurface },
  row: { flexDirection: "row", alignItems: "center", gap: spacing.md, padding: spacing.lg, borderRadius: radius.md, borderWidth: 2, borderColor: colors.border },
  title: { fontFamily: fonts.text, fontWeight: "800", fontSize: 15, color: colors.onSurface },
  meta: { fontFamily: fonts.text, fontSize: 12, color: colors.muted },
}));
