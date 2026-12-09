import { Link, useLocalSearchParams, useRouter } from "expo-router";
import { useState } from "react";
import { Pressable, Text, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useAuth } from "@/src/auth";
import { Field, FormError } from "@/src/components/field";
import { Button, Container, ScreenHeader } from "@/src/components/ui";
import { STATUTS } from "@/src/constants";
import { fonts, makeStyles, radius, spacing } from "@/src/theme";

export function StatutPicker({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const styles = useStyles();
  return (
    <View style={styles.grid}>
      {STATUTS.map((s) => {
        const on = s.value === value;
        return (
          <Pressable key={s.value} testID={`statut-option-${s.value}`} onPress={() => onChange(s.value)} style={[styles.opt, on && styles.optOn]}>
            <Text style={[styles.optText, on && styles.optTextOn]}>{s.label}</Text>
          </Pressable>
        );
      })}
    </View>
  );
}

export default function Register() {
  const router = useRouter();
  const { next } = useLocalSearchParams<{ next?: string }>();
  const insets = useSafeAreaInsets();
  const { register } = useAuth();
  const styles = useStyles();
  const [pseudo, setPseudo] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [statut, setStatut] = useState("pompier_volontaire");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setError(null);
    if (pseudo.trim().length < 2) return setError("Le pseudonyme doit contenir au moins 2 caractères.");
    if (!/^\S+@\S+\.\S+$/.test(email.trim())) return setError("Adresse email invalide.");
    if (password.length < 8) return setError("Le mot de passe doit contenir au moins 8 caractères.");
    setBusy(true);
    try {
      await register({ email: email.trim(), password, pseudo: pseudo.trim(), statut });
      router.replace((next && next.startsWith("/") ? next : "/(tabs)") as any);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.root}>
      <ScreenHeader title="Créer un compte" onBack={() => (router.canGoBack() ? router.back() : router.replace("/"))} />
      <KeyboardAwareScrollView bottomOffset={24} contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }} keyboardShouldPersistTaps="handled">
        <Container style={{ gap: spacing.lg }}>
          <Text style={styles.title}>Rejoignez le binôme</Text>
          <Field label="Pseudonyme" testID="register-pseudo-input" value={pseudo} onChangeText={setPseudo} placeholder="Ex : Sergent_Martin" maxLength={30} />
          <Field label="Email" testID="register-email-input" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" placeholder="vous@exemple.fr" />
          <Field label="Mot de passe (8 caractères min.)" testID="register-password-input" value={password} onChangeText={setPassword} secureTextEntry placeholder="••••••••" />
          <Text style={styles.label}>Votre statut</Text>
          <StatutPicker value={statut} onChange={setStatut} />
          <FormError message={error} testID="register-error" />
          <Button label="Créer mon compte" variant="secondary" onPress={submit} loading={busy} testID="register-submit-button" />
          <Text style={styles.sub}>
            Déjà inscrit ?{" "}
            <Link href="/login" replace style={styles.link} testID="go-login-link">Se connecter</Link>
          </Text>
        </Container>
      </KeyboardAwareScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 26, color: colors.onSurface, marginTop: spacing.md },
  label: { fontFamily: fonts.text, fontWeight: "800", fontSize: 13, color: colors.onSurfaceSecondary },
  sub: { fontFamily: fonts.text, fontSize: 15, color: colors.muted },
  link: { color: colors.brandSecondary, fontWeight: "800" },
  grid: { flexDirection: "row", flexWrap: "wrap", gap: spacing.sm },
  opt: { minHeight: 44, paddingHorizontal: spacing.md, justifyContent: "center", borderRadius: radius.md, borderWidth: 2, borderColor: colors.border, backgroundColor: colors.surface },
  optOn: { borderColor: colors.brandPrimary, backgroundColor: colors.brandTertiary },
  optText: { fontFamily: fonts.text, fontWeight: "700", fontSize: 14, color: colors.onSurfaceSecondary },
  optTextOn: { color: colors.brandPrimary },
}));
