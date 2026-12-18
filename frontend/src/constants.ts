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

export const specialtyIcon = (code?: string | null): IconName =>
  (({ SUAP: "ambulance", INC: "fire", SR: "car-emergency", FDF: "pine-tree-fire" }) as Record<string, IconName>)[
    (code ?? "").toUpperCase()
  ] ?? "school";

export const KIND_LABELS: Record<Kind, { one: string; many: string }> = {
  specialties: { one: "Cours", many: "Cours" },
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

// User-supplied vehicle illustrations, compressed to WebP (same file names) and bundled with the app.
export const IMAGES = {
  hero: require("@/assets/images/vehicles/Camion de pompiers au coucher du soleil.webp"),
  fpt: require("@/assets/images/vehicles/Camion de pompiers FPT français détaillé.webp"),
  vsavScene: require("@/assets/images/vehicles/VSAV des Sapeurs-Pompiers au Crépuscule.webp"),
  vsav: require("@/assets/images/vehicles/VSAV des sapeurs-pompiers français.webp"),
};
const SPECIALTY_IMAGES: Record<string, number> = { SUAP: IMAGES.vsavScene, INC: IMAGES.hero };
export const specialtyImage = (code?: string | null) => (code ? SPECIALTY_IMAGES[code.toUpperCase()] : undefined);
