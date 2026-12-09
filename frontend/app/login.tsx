import { Link, useLocalSearchParams, useRouter } from "expo-router";
import { useState } from "react";
import { Text, View } from "react-native";
import { KeyboardAwareScrollView } from "react-native-keyboard-controller";
import { useSafeAreaInsets } from "react-native-safe-area-context";

import { useAuth } from "@/src/auth";
import { Field, FormError } from "@/src/components/field";
import { Button, Container, ScreenHeader } from "@/src/components/ui";
import { fonts, makeStyles, spacing } from "@/src/theme";

export default function Login() {
  const router = useRouter();
  const { next } = useLocalSearchParams<{ next?: string }>();
  const insets = useSafeAreaInsets();
  const { login } = useAuth();
  const styles = useStyles();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const submit = async () => {
    setError(null);
    if (!email.trim() || !password) return setError("Renseignez votre email et votre mot de passe.");
    setBusy(true);
    try {
      await login(email.trim(), password);
      router.replace((next && next.startsWith("/") ? next : "/(tabs)") as any);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <View style={styles.root}>
      <ScreenHeader title="Connexion" onBack={() => (router.canGoBack() ? router.back() : router.replace("/"))} />
      <KeyboardAwareScrollView bottomOffset={24} contentContainerStyle={{ padding: spacing.lg, paddingBottom: insets.bottom + spacing.xl }} keyboardShouldPersistTaps="handled">
        <Container style={{ gap: spacing.lg }}>
          <Text style={styles.title}>Bon retour parmi nous !</Text>
          <Text style={styles.sub}>Connectez-vous pour reprendre votre progression.</Text>
          <Field label="Email" testID="login-email-input" value={email} onChangeText={setEmail} autoCapitalize="none" keyboardType="email-address" autoComplete="email" placeholder="vous@exemple.fr" />
          <Field label="Mot de passe" testID="login-password-input" value={password} onChangeText={setPassword} secureTextEntry placeholder="••••••••" onSubmitEditing={submit} />
          <FormError message={error} testID="login-error" />
          <Button label="Se connecter" onPress={submit} loading={busy} testID="login-submit-button" />
          <Text style={styles.sub}>
            Pas encore de compte ?{" "}
            <Link href="/register" replace style={styles.link} testID="go-register-link">Créer un compte</Link>
          </Text>
        </Container>
      </KeyboardAwareScrollView>
    </View>
  );
}

const useStyles = makeStyles((colors) => ({
  root: { flex: 1, backgroundColor: colors.surface },
  title: { fontFamily: fonts.display, fontWeight: "600", fontSize: 26, color: colors.onSurface, marginTop: spacing.md },
  sub: { fontFamily: fonts.text, fontSize: 15, color: colors.muted, lineHeight: 22 },
  link: { color: colors.brandSecondary, fontWeight: "800" },
}));
