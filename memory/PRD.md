# Un Binôme Indissociable — PRD

## Original problem statement
Free training/revision app (French) for civil security actors (SPP, SPV, UIISC/RIISC, secouristes, santé, sauveteurs, civils). Navy + red identity, Duolingo-inspired playful/professional UI, responsive. Pages: public home, auth, dashboard, profile, specialty library, specialty page, themes/chapters, course, QCM with correction, results/stats, admin. Hierarchy Spécialité → Thème → Chapitre → Sous-chapitre → Cours → Exercices. Initial specialties: SUAP, INCENDIE, SECOURS ROUTIER, FEUX DE FORÊT. Architecture ready for Supabase later; no fake data.

## User choices
- Built-in backend (FastAPI + MongoDB + JWT), migratable to Supabase later (collections named like future tables)
- Admin seeded by email from backend/.env (admin@binome-indissociable.fr)
- Only 4 empty specialties seeded; content entered via admin
- Predefined icon avatars

## Implemented (2026-12-09)
- Backend: JWT auth (bcrypt), profile (pseudo/statut/avatar), generic content tree CRUD with publish/unpublish, specialty tree, server-side QCM attempts (multi-correct, immediate correction + explanation, mistakes logged, score), stats/streak/history/mistakes, admin users & overview
- Frontend (Expo Router): landing, login/register, tabs (Accueil, Spécialités, Stats, Profil; NativeTabs on iOS 26+), specialty, theme (chapters/sub-chapters/courses), course reader, QCM, results, admin (dashboard, content drill-down, editor with answers)
- Tested: backend 16/16, all frontend flows pass (iteration_1)

## Update (2026-12-09) — SUAP / PSE content
- Imported the 197 fiches of the Références techniques nationales PSE (DGSCGC, juillet 2026) into SUAP: themes PSE 1 (fiches PSE①, 117) and PSE 2 (fiches PSE② + complementary fiches, 80) → 13 RTN chapters → sub-chapters Apports de connaissances / Procédures / Fiches techniques → one course per fiche
- Parser: backend/seeds/parse_rtn_pse.py → backend/seeds/pse_rtn.json; auto-imported once at startup (source="RTN-PSE"), so production gets it too
- AI pass (Claude Sonnet 5.5, Emergent key): seeds/generate_pse_ai.py → seeds/pse_ai.json (resumable). Each course gets a condensed 'essentiel' text, a native step schema (courses.schema) and 4 QCM. Applied at startup by seed_pse_ai (marker ai_v=1)
- Status: 66/197 fiches done (LLM key budget still exhausted on 2026-12-09 retry) — rerun `python3 seeds/generate_pse_ai.py` after top-up, then restart backend. Prompt now forces a schema for FT (manœuvres) and PR fiches
- QCM animations: animated answer tiles (pop/bounce/shake), gliding progress bar, pulsing score, spring feedback sheet, count-up results

## Backlog
- P1: password reset, user deletion/role management in admin, cascade cleanup of attempts on course delete, hide content under unpublished parents
- P1: Supabase migration (auth, DB, storage)
- P2 (future): flammes & gouttes d'eau, cartes RETEX, clans, duels, échanges de cartes, notifications, import PDF + IA, image upload for specialties

## Update (2026-12-09) — Training modes
- Examen blanc (mode exam): up to 30 random questions from a PSE level, 30 min (server-enforced, client deadline timer), correction at end only
- Révision des erreurs (mode review): up to 20 unresolved wrong questions; correct answer resolves them; stats.to_review
- Défi Binôme: POST /api/challenges from a finished attempt → 6-char code + share link (/challenge/{code}), leaderboard of best scores, /challenge join screen, login `next` redirect
- AI generation still blocked by Universal Key budget (66/197 fiches have QCM)

## Update (2026-12-09) — Official pages & tables
- Rendered RTN PDF pages 10–389 to backend/static/rtn/p-XXX.jpg (served at /api/static/rtn), courses.pages lists each fiche's pages (seed_pse_pages) → "Fiche officielle" thumbnails + full-screen reader in every SUAP course (all tables/figures preserved)
- Course renderer supports markdown tables ("| a | b |"); AI prompt now asks to reproduce key tables

## Update (2026-12-09) — Google AdMob
- react-native-google-mobile-ads + expo-tracking-transparency; src/ads/index.tsx (native, lazy require, disabled in Expo Go) / index.web.tsx (no-op)
- UMP consent form (GDPR) → iOS ATT → init; banner on dashboard + library; interstitial every 2nd finished quiz; rewarded video unlocks extra exam blanc (1 free/day, only when ads available)
- Currently Google TEST app IDs (app.json plugin) and test unit IDs (EXPO_PUBLIC_ADMOB_* empty in frontend/.env) — replace with real IDs before store release

## Update (2026-12-09) — PSC theme
- New SUAP theme "PSC — Premiers secours citoyen" (order first): 3 chapters, 25 fiches (RTN PSC juillet 2026), seeds/psc_rtn.json + seeds/psc_ai.json (hand-written condensed course, schema, tables, 2–4 QCM each = 69 questions), official pages in backend/static/psc, courses.pages_dir="psc". Seeded once by seed_psc (source RTN-PSC)

## Update (2026-12-18) — Parcours, sources, illustrations, QCM x20
- Home = Duolingo-like path (src/components/learning-path.tsx): SUAP/INCENDIE/SR selector (only SUAP active), PSC 1 → PSE 1 → PSE 2; chapter dots + "Validation" exam dot per level; level validated by exam ≥ 80 %; next level locked until then. GET /api/me/path. Animated VSAV SVG drives to current dot. "Tous les cours" free access section.
- SUAP = "Secours d'urgence et d'assistance aux personnes" (migrate_texts at startup).
- courses.source_doc (admin editable "Source"), shown under course text, schema and official pages (SourceNote).
- Photos replaced by SVG illustrations (src/components/illustrations.tsx: VSAV, FPT, CCF, secouriste tenue F1, sac de secours, DAE).
- QCM: seeds/generate_qcm_more.py → seeds/qcm_extra.json (≥20 per course), applied by seed_qcm_extra (source QCM-EXTRA, qx_n). Sessions of 10 random questions, avoiding previous session's questions, answer order shuffled per attempt (attempt.perms).

## Update (2026-12-18 b) — 3-level path, user images, videos
- Home = level 1 category cards (SUAP active; INCENDIE/SR "Bientôt"); /path/[category] = level 2 (PSC1/PSE1/PSE2 lock cards); /path/level/[themeId] = level 3 winding path, one dot per course + Validation dot, SVG VSAV.
- User images (public assets) in src/constants.ts IMAGES: landing hero, SUAP/INC specialty cards & hero, category cards.
- QCM button: "Passer au QCM" (Button keepCase).
- YouTube: seeds/fetch_playlists.py (env PSE1_PLAYLIST_ID/PSE2_PLAYLIST_ID, yt-dlp metadata only) → seeds/videos.json (62 courses, 64 videos), seed_videos at startup → courses.videos; CourseVideos + YouTubeEmbed (WebView native / iframe web). Unmatched: KofRk1pBV5I (untitled/unavailable).

## Update (2026-12-18 c) — hearts, strict path, legal, PSC videos
- Path has its own storage (path_progress per course, path_levels per level) fed only by modes "path" / "path_exam"; free "Cours" QCMs never count. Server enforces order (403 if previous step not validated, exam needs all courses, level needs previous level).
- Step validated only if ≥ 80 %; below → −1 heart. Hearts: users.hearts / hearts_at, 5 max, +1 every 2 h (lazy, timestamp-based), GET /api/me/hearts; 0 hearts → 403 {code:no_hearts,next_in}.
- Frontend: HeartsPill (header, tap = countdown), NoHearts screen in quiz, green road segments animate for newly validated steps, ambulance = user VSAV image; images compressed to WebP in assets/images/vehicles (same names).
- "Spécialité(s)" renamed "Cours". LegalGate popup at every launch + DisclaimerBanner on home; videos disclaimer; video owner per video.
- PSC playlist (env PSC_PLAYLIST_ID) → seeds/videos_psc.json (9 videos, 8 courses, channel MAIF).

## Update (2026-12-26) — INCENDIE: first GTO
- GTO « Établissements et techniques d'extinction » (2018) → INC theme (source GTO-ETE): 3 chapters (Ressources en eau, Établissements, Techniques d'extinction), subchapters Généralités/Fiches techniques, 19 courses, 22 QCM each (418), 17 schemas, official pages static/gto-ete.
- Files: seeds/gto_ete.json (fiches+pages+text), seeds/generate_gto_ai.py (resumable, --fix-format), seeds/gto_ete_ai.json; server.py GTO_GUIDES + seed_gto(); add next guides by appending to GTO_GUIDES.
- Path per category: PATH_LEVELS {SUAP, INC}; GET /api/me/path?category=INC; INC active on home; one level per GTO.
- Pending: 4 other uploaded GTOs (Sauvetage et mise en sécurité, Milieux vicié 2019 + V2, Sauvegarde opérationnelle) awaiting user validation of the model; 2 more GTOs to come from user.

## Update (2026-12-26 b) — INCENDIE: all GTOs
- 4 more GTO themes (latest versions only): Engagement en milieu vicié V2 (GTO-MV, 15 courses), Sauvetages et mises en sécurité V2 (GTO-SMS, 14), Ventilation opérationnelle 2019 (GTO-VEN, 21), Sauvegarde opérationnelle 2024 (GTO-SOP, 13). INC path order: ETE → ARI → SMS → VENT → SAUV.
- Scanned PDFs (V2, sauvegarde) transcribed with seeds/ocr_pdf.py (Gemini vision); seeds/build_gto.py SPECS holds page ranges; seed_gto only seeds complete guides.
- Older versions (Sauvetage V1.1 2020, Milieu vicié 2019) not imported (superseded).

## Update (2026-12-27) — one schema per manoeuvre
- seeds/generate_schemas.py → seeds/schemas_extra.json ("<source>:<code>" → list); seed_schemas() sets courses.schemas at startup (existing `schema` kept, only uncovered manoeuvres added; courses without schema get theirs).
- Schema = titre, materiel[], roles[], etapes[{titre,detail,icone (MDI whitelist)}], vigilance[]; SchemaView renders pictograms, Matériel chips, Qui fait quoi, Points de vigilance. 417 new schemas on 145 courses (SUAP + INCENDIE).

## Update (2026-12-27 b) — guided manoeuvre mode + INCENDIE mock exam
- /manoeuvre/[courseId]?i=main|<n>: prep (matériel, rôles, best time) → one step per screen (big pictogram, detail, next hint, progress bar, stopwatch) → finish (time, best time stored locally `man_best_<course>_<i>`, vigilance checklist, Recommencer). Entry: "Mode manœuvre guidée" button on every step schema.
- Exam: POST /attempts {mode:"exam", specialty_id} = 30 questions from all themes of a specialty; exam screen has SUAP section + INCENDIE section (INCENDIE complet + one card per GTO). Quiz param ?spec=.

## Update (2026-12-27 c) — all categories complete
- 4 new guides (seeds/make_spec.py proposes chapter/fiche page ranges -> seeds/specs/<name>.json, build_gto.py reads them; scanned/garbled PDFs OCR'd with ocr_pdf.py):
  GDO-SSUAP (SUAP level "SSUAP" after PSE 2, 15 courses), GDO-STR incendies de structures (INC level "GDO", 29 courses incl. fiches scientifiques), GDO-SR milieu routier 2025 (SR, 26), GTO FDF (FDF, 23).
- GTO_GUIDES tuples now carry the specialty code; PATH_LEVELS built per category (SUAP, INC, SR, FDF). Home: SR + FDF categories active; exam screen lists every category (+ "complet" exam when >1 guide). Schemas per manoeuvre generated for new guides too.

## Update (2026-12-30) — Full DGSCGC catalogue, lot 1 (structure)
- Inventory docx (140 PDF links) → /tmp/inv (manifest, downloads, OCR of scanned TOCs). seeds/catalog_docs.json (id → title/type/url/status), seeds/catalog_def.py (9 categories in order SUAP, INC, JSP, PREPA, SR, FDF, SPE, EMP, DOC + 51 themes with their documents / link sources), seeds/plan_catalog.py → seeds/catalog_plan.json (chapters → sub-chapters → courses, docs + pages per course), seed_catalog() in server.py (source CAT-<cat>-<code>; courses status "a_completer" + references; link themes copy courses as link_of).
- link_of: course reused in another category; content, questions and progress are the target's (path, course QCM, tree completion).
- Path: courses still "a_completer" (own or target) are hidden; levels without courses hidden. Themes expose questions_count; exam screen hides themes with < 5 questions.
- Correspondence table: /app/memory/correspondance.md. Next lots: write content (essentiel, procedures, schemas, 10+ QCM) per theme: INC → JSP → PREPA → SR → FDF → SPE → EMP → DOC.

## Update (2026-12-30 b) — lot 2 Incendie + user decisions
- Logigrammes PSC (d096) / PSE (d097) and PIO incendie → existing courses via seeds/map_refs.py → seeds/refs_extra.json (references + extra_pages images static/logi-psc|logi-pse), seed_refs_extra(); content untouched.
- Exports: /api/static/exports/correspondance.csv|.md, rapport_lot_inc.md (seeds/lot_report.py <CAT>).
- seeds/generate_catalog.py merge|write <CAT>: merge duplicate subjects (catalog_merge.json: keep ← absorb; absorbed course = link_of kept, unpublished when same category), write kept courses in 10-part model (catalog_ai.json: objectifs, connaissances, procedure, fiche_technique, vigilance, a_retenir, schemas, ≥20 questions, contradictions). seed_catalog_content() applies; course screen shows references + "Partenariat" placeholder for CAT- courses.
- Lot 2 INC: 164 planned, 83 absorbed in 53 merges, 81 written (~2 000 questions). Next lots: JSP → PREPA → SR → FDF → SPE → EMP → DOC.
- Lot 3 JSP/JMP (2026-12-30): 34 courses written (902 Q), 0 merges, JSEC = renvoi PSC. generate_catalog.py verify <CAT> checks sensitive figures against sources (chiffres_non_verifies / chiffres_scan) → lot_report. Exam screen lists all categories except SUAP (themes <5 Q hidden). Iteration 15 passed (39/39).
- Audit 2026-12-30: written courses all visible; empty categories = lots not yet done (PREPA lot4, SR lot5, FDF lot6, SPE lot7, EMP lot8, DOC lot9; SUAP GQS unassigned). Renvois: PREPA-PCMD→EMP-CMD, PREPA-PDOC→DOC-CORP, SR-SCOND→SPE-COND, JSP-JSEC→RTN-PSC. Fix: unwritten CAT courses description "" (was doc-type list).
- Lot 4 (2026-12-30): PREPA CADRE 13 written (Légifrance texts d137-139 crawled into /tmp/inv/pdf/*.txt, now 'ok'), SUAP GQS 2 written + 13 renvois PSC (merge "visible": keep_visible). Home cards show written/total (WRITTEN_CACHE, cleared on admin edit). export_corr.py regenerates correspondance from DB. Tree returns link target status. Iteration 16 passed. Sub-lots planned for SPE (7a-7e). generate_catalog.py ends with os._exit(0) (processes used to hang).
- GQS first in SUAP path (PATH_LEVELS sort); migrate_gqs_first() once (db.meta gqs_first) flags users.suap_legacy (43) → not locked behind GQS. Iteration 17 passed.
- Lot 5 SR VEA: 10 written (272 Q), 4 renvois → INC-ELEC (2 targets; path dedupes links to the same target per level). Scanned figures double-checked: ocr_pdf.py OCR_MODEL=anthropic/... → <doc>_ocr2.json, verify() requires figure in both readings; digits() normalises "20 000". WRITTEN_CACHE cleared after every admin write.
- 2026-12-30: category PREPA deleted entirely at user request (catalog_def, home card, path titles, DB: 1 specialty, 3 themes, 10 chapters, 21 subchapters, 64 courses incl. 51 links, 361 questions; catalog_ai/merge PREPA keys removed; old report moved to /tmp). /path/<unknown> redirects home.
- Reorg 2026-12-30: categories now SUAP, INC, JSP, SPE only. catalog_def.RECLASS (source -> (category, path group)) + GROUP_TITLES; seeds/reorg_categories.py moved themes (ids unchanged, specialty_id updated on themes/chapters/subchapters/courses/questions/attempts/mistakes), deleted empty SR/FDF/EMP/DOC specialties, JSP-only texts (JMP removed; 1 JMP-only question archived published=False). PATH_LEVELS entries (source, short, group): lock chain per group; SPE groups SR, FDF, ENC, others per theme; level.group shown as header. EMP/DOC merge proposals rejected (wrong); seed now only absorbs CAT- keys. Totals unchanged: 1546 courses (1463 published), 12052 questions.
- Display: removed numberOfLines truncations, header wraps, narrow (<380px) home cards, path node spacing grows with label length.
- Lot 6 FDF (in SPE): 96 written (2739 Q, 154 schemas), 7 renvois to GDO-FDF kept visible. d024 GNR FDF fully OCR'd twice (gemini + claude). annotate_figures.py <CAT> marks unverified figures "(à vérifier)" in course text (course.a_verifier) ; 2 questions with such figures unpublished.
- Lot 6 fixes: 3 wrong FDF renvois reverted and written (99 written, 4 renvois). Counters count each subject once (links to same-category target excluded from written & total: SUAP 239/253, SPE 162/772). Renvoi screen shows own title + "Cours partagé : contenu du cours « X »" (linked_title). Iteration 19.
