import type { IconName } from "@/src/components/ui";
import type { Kind } from "@/src/api";

export const STATUTS: { value: string; label: string }[] = [
  { value: "pompier_pro", label: "Sapeur-pompier professionnel" },
  { value: "pompier_volontaire", label: "Sapeur-pompier volontaire" },
  { value: "uiisc_riisc", label: "UIISC / RIISC" },
  { value: "secouriste", label: "Secouriste" },
  { value: "sante", label: "Personnel de santé" },
  { value: "sauveteur", label: "Sauveteur" },
  { value: "civil", label: "Civil" },
  { value: "autre", label: "Autre" },
];

export const statutLabel = (v?: string) => STATUTS.find((s) => s.value === v)?.label ?? "Autre";

export const AVATARS: IconName[] = [
  "shield-account",
  "fire",
  "fire-truck",
  "ambulance",
  "medical-bag",
  "heart-pulse",
  "lifebuoy",
  "account-hard-hat",
  "pine-tree-fire",
  "car-emergency",
  "star-four-points",
  "trophy",
];

const IMAGES: Record<string, string> = {
  SUAP: "https://images.pexels.com/photos/8942043/pexels-photo-8942043.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940",
  INC: "https://images.unsplash.com/photo-1576707995936-a6cffe26ef7b?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
  SR: "https://images.unsplash.com/photo-1556086744-7502d61b1af5?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
  FDF: "https://images.unsplash.com/photo-1613858636109-354616495373?crop=entropy&cs=srgb&fm=jpg&q=85&w=900",
};

export const HERO_IMAGE = IMAGES.INC;

export const specialtyImage = (s: { code?: string | null; image_url?: string | null }) =>
  s.image_url || (s.code ? IMAGES[s.code.toUpperCase()] : undefined);

export const specialtyIcon = (code?: string | null): IconName =>
  (({ SUAP: "ambulance", INC: "fire", SR: "car-emergency", FDF: "pine-tree-fire" }) as Record<string, IconName>)[
    (code ?? "").toUpperCase()
  ] ?? "school";

export const KIND_LABELS: Record<Kind, { one: string; many: string }> = {
  specialties: { one: "Spécialité", many: "Spécialités" },
  themes: { one: "Thème", many: "Thèmes" },
  chapters: { one: "Chapitre", many: "Chapitres" },
  subchapters: { one: "Sous-chapitre", many: "Sous-chapitres" },
  courses: { one: "Cours", many: "Cours" },
  questions: { one: "Question", many: "Questions" },
};

export const CHILD_KIND: Partial<Record<Kind, Kind>> = {
  specialties: "themes",
  themes: "chapters",
  chapters: "subchapters",
  subchapters: "courses",
  courses: "questions",
};

export const formatDate = (iso: string) =>
  new Date(iso).toLocaleDateString("fr-FR", { day: "2-digit", month: "short", year: "numeric" });
