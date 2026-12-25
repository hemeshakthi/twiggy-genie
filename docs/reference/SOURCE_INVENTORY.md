# Phase 0 Source Inventory

Generated during Phase 0 intake. All original archives and files in `Downloads/` and `.user_uploaded/` remain unmodified.

## 1. Master Guide & Loose Reference Documents

| Source File | Repo Location | Size (bytes) | SHA-256 | Notes |
|---|---|---:|---|---|
| `TWIGGY_GENIE_ANTIGRAVITY_MASTER_EXECUTION_GUIDE.md` | `docs/TWIGGY_GENIE_ANTIGRAVITY_MASTER_EXECUTION_GUIDE.md` | 170926 | `7c6e3f9bf57c4b1883be6e4a6374569b12a88323ed971b0e2818eaf79797f22b` | Canonical Markdown master guide (56-page PDF matches `TWIGGY_GENIE_ANTIGRAVITY_MASTER_EXECUTION_GUIDE.pdf`). |
| `ARCHITECTURE_REVIEW.md` | `docs/reference/loose/ARCHITECTURE_REVIEW.md` | 9286 | `a8ef9261d7b51b9ea32ea6cb55734f7781fd0c2b5129bee70fa2a5e6ea1e4bce` | Superseded only where Build Plan V3 differs. |
| `TRACEABILITY.md` | `docs/reference/loose/TRACEABILITY.md` | 20100 | `22062ff8b4777478dee9bb69474ad4e7f45b160e00e86141f7a0cd74365f591b` | Required starting edge-case and acceptance register. |
| `UI_UX_SPECIFICATION (1).md` | `docs/reference/loose/UI_UX_SPECIFICATION (1).md` | 2966 | `232a4fa683f7a739f6ae0504794613bc2a663d7fb2e7ee47c02e5ae78f2b1d4c` | Original 15-screen list & wireframes. |
| `IMAGE_PROMPTS (1).md` | `docs/reference/loose/IMAGE_PROMPTS (1).md` | 16591 | `de227d533b016515420ae4e3c4b3c7743ccc7e120135235c902564278e4e0a14` | Earlier 46-concept prompts (140 lines; matches earlier IMAGE_PROMPTS (2).md). |
| `twiggy_step1a.zip:docs/BUILD_PLAN.md` | `docs/reference/loose/BUILD_PLAN_v3.md` | 4369 | `1ad63e18f48c4bf35181950495d6a020095f8ba769739aef2df768aefdd626ac` | Matches `BUILD_PLAN (1).md` (Build Plan v3, 62 lines). |
| `ChatGPT Image Dec 23, 2026, 12_02_53 PM.webp` | `docs/reference/screenshots/ChatGPT Image Dec 23, 2026, 12_02_53 PM.webp` | 61100 | `7e48b3a2aa45d048f852114002a6e2fd595cfd2a75ef5a2bdce095f1c4c9297f` | Portal/scoring/Round-1 feedback screenshot (not a UI screen asset). |
| `ChatGPT Image Dec 23, 2026, 12_02_58 PM.webp` | `docs/reference/screenshots/ChatGPT Image Dec 23, 2026, 12_02_58 PM.webp` | 46856 | `9aa1a9593c2ba1fceb1c938bb35dd7adac4bb759b3563d04724db031e6c86bb0` | Portal/scoring/Round-1 feedback screenshot (not a UI screen asset). |
| `ChatGPT Image Dec 23, 2026, 12_08_43 PM.webp` | `docs/reference/screenshots/ChatGPT Image Dec 23, 2026, 12_08_43 PM.webp` | 27256 | `650ebcfa98f344b41779d51d44f6055312c21cd256b7755aa0d95de72f11cf9a` | Portal/scoring/Round-1 feedback screenshot (not a UI screen asset). |

### Absent / Superseded Loose Files Noted at Phase 0
- `BUILD_PLAN (1).md`, `IMAGE_PROMPTS (2).md`, `FULL TWIGGY.txt`, and `Pasted text(20261225-*).txt` were not present under those exact filenames in `Downloads/` at Phase 0 intake (`BUILD_PLAN (1).md` and `IMAGE_PROMPTS (2).md` were read in the initial session and match `twiggy_step1a.zip:docs/BUILD_PLAN.md` and `IMAGE_PROMPTS (1).md`; the pasted rules/problem statement/plan details are consolidated in `docs/TWIGGY_GENIE_ANTIGRAVITY_MASTER_EXECUTION_GUIDE.md` and `docs/reference/`).

## 2. Official Competition Dataset (`1797832421911-twiggy_genie_v1.zip`)

- Archive: `1797832421911-twiggy_genie_v1.zip` (87361 bytes, SHA-256: `c05d33d4d9099778d618b759b38c6c995690047e83b50cb12ba56ad35ce5c68f`)

| Member | Repo Location | Size (bytes) | SHA-256 |
|---|---|---:|---|
| `twiggy_genie_v1/README.md` | `dataset/README.md` | 1438 | `15ee2593a9cf02bf73914b46c2cd5a4428fb03dbbb85daa2b59443a3c3c320b2` |
| `twiggy_genie_v1/dishes.csv` | `dataset/dishes.csv` | 191365 | `ed8fe10bc0f576be5444e81fe093d5c9e68ee53c09640669550bb54640b92f95` |
| `twiggy_genie_v1/dishes.json` | `dataset/dishes.json` | 720446 | `c83e1dea36bc499cc46e5b01205694a7c3315d16720ab6caea08b3ed15b15c23` |
| `twiggy_genie_v1/intents.json` | `dataset/intents.json` | 8788 | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |
| `twiggy_genie_v1/restaurants.csv` | `dataset/restaurants.csv` | 16460 | `49dd90a100c5cab710b88e5e828d7276fa050f7d9f3ebf842f0caca1d6814dd8` |
| `twiggy_genie_v1/restaurants.json` | `dataset/restaurants.json` | 35463 | `4b5456c2fc5d90e8f641a93bf0ed376503597e3eab25f3b7b5b1142235eaed08` |

## 3. Extracted Reference Archives

### `twiggy_product_experience` (`twiggy_product_experience.zip`)
- Size: 19716 bytes | SHA-256: `c7aa3cd0d60d56c41f06a8bac78b65e38f336fceb2654a4800eee1988a0ab8d3`
- Extracted to: `docs/reference/twiggy_product_experience/`

| Archive Member | Size (bytes) | SHA-256 |
|---|---:|---|
| `product-experience/AI_EXPERIENCE_SPECIFICATION.md` | 1554 | `8e7247e42925d2315c424129159a1fe44a3f6437ce033fecd9c8564c97554478` |
| `product-experience/BONUS_FEATURE_SPECIFICATION.md` | 958 | `e3132ef06ea916b70cf9352ddc51fc5f2169ae2680b8c2451fbd318583e6d0e8` |
| `product-experience/COMPETITOR_RESEARCH.md` | 2275 | `ed1b9ab91af76646be13d681f3ff4d2f669844becafeea7eb64185c97ca690e1` |
| `product-experience/DESIGN_DECISIONS.md` | 817 | `58cc748d16ae14214adab52b2b69deacae912431a12320b51fb7f7a24c2836c2` |
| `product-experience/DESIGN_SYSTEM.md` | 1359 | `14a3f765b8176e6e1272413a8fcf558071f6ed39f63a11cbcaacb4e2b0b9c30b` |
| `product-experience/FEATURE_CATALOGUE.md` | 1745 | `982c227d04fd13ab255ec917464913513bddf674550d0a0629be079ec3c48bff` |
| `product-experience/FEATURE_TRACEABILITY.md` | 8513 | `f981c8014624e2f65da000502b37e10bd271ecb67065817f99b8ff5dc4b0d0cc` |
| `product-experience/FRONTEND_IMPLEMENTATION_ROADMAP.md` | 764 | `8e47439e659202c513bac5bf404a56ab11050d5eb1311fb1ac5c3b66205d0476` |
| `product-experience/FRONTEND_TEST_PLAN.md` | 736 | `b3283722c5d7d65dbf9c5858b749c8291c82480391711d9df5161a5766fb6c76` |
| `product-experience/INFORMATION_ARCHITECTURE.md` | 888 | `163bb62e0d4db8114bd49b9507bd3f4b4fae156b995095423558df868dfd2513` |
| `product-experience/INTERACTION_SPECIFICATION.md` | 1905 | `305f0b196711422e5f57bac686dc0579e158703316e9173a34ec856389a454a9` |
| `product-experience/OPEN_SOURCE_RESEARCH.md` | 3083 | `b4e9482604d73a32c495a286ae952f19d1da570cbaa85d9c95746cb5da7683b4` |
| `product-experience/PRODUCT_EXPERIENCE_STRATEGY.md` | 1239 | `931f6ffd2f2b41b5d073fcc48a9ef45f467c91ff9998085fa00e4b81cc4c263b` |
| `product-experience/SCREEN_TO_API_MATRIX.md` | 2423 | `ac278608e27a64d4e12a412caa1c14f48a95724a0b6ec3c93dadc7cc51171b87` |
| `product-experience/UI_EDGE_CASE_REGISTER.md` | 2334 | `b99b4b8651e960c5e33a70900d16b3372cdcc1535dbf494c0c128ab09e55a4bf` |
| `product-experience/UI_UX_SPECIFICATION.md` | 2966 | `232a4fa683f7a739f6ae0504794613bc2a663d7fb2e7ee47c02e5ae78f2b1d4c` |
| `product-experience/USER_JOURNEYS.md` | 1154 | `4ff4ac2208ea823447410d1fa8fac4b4a522abdeb873e67bf71a22679a66be5f` |

### `twiggy_genie_plan` (`twiggy_genie_plan.zip`)
- Size: 9442 bytes | SHA-256: `f8a6982b3e073dafcccc25ba8a3166f90186f0b7352825d7af7b7182982865c1`
- Extracted to: `docs/reference/twiggy_genie_plan/`

| Archive Member | Size (bytes) | SHA-256 |
|---|---:|---|
| `CLAUDE_CODE_KICKOFF.md` | 1097 | `46d344cd36a400a9e874a910add4efafb8754022e1f2f13bc0bcaa302762a0af` |
| `docs/ARCHITECTURE.md` | 5860 | `b5717a4019699f9aa3ac446448f4d8fd4bee579d721ea4fd8651567559a26991` |
| `docs/AUDIT.md` | 5424 | `483a9ed48a14f85eb6140030c78c459e44a4f2f836cccb95009aaaa5032bd3b6` |
| `docs/BUILD_PLAN.md` | 2250 | `beb99f2323cb2fede845411cb4a3a1f78166da3b8e450d51e3c3c1c28d38fe5d` |
| `scripts/audit_dataset.py` | 1150 | `45b9d826bc793a8e226e3c53829f61156119470b727f510c8207d4acc67e3921` |

### `twiggy_images_prepared` (`twiggy_images_prepared.zip`)
- Size: 17609 bytes | SHA-256: `067e6f6278550f0cd345cadd55c5d5a96e8fa3af07073039be7e529ca494e7b6`
- Extracted to: `docs/reference/twiggy_images_prepared/`

| Archive Member | Size (bytes) | SHA-256 |
|---|---:|---|
| `README.md` | 2253 | `867d61949b930300b250739f69b366c75460027ca2fec9db389911f4104dc28a` |
| `docs/product-experience/IMAGE_SYSTEM.md` | 1050 | `877a719dc2be2344c91798032e26e8f4981a517b4d10afddb4b08fbe55bb74aa` |
| `images/PROMPTS.md` | 35014 | `8bb6e63c542342a74787af1ecf54ec4d40aa301a7cd82dc526e213954a3ed7d4` |
| `images/manifest.json` | 91917 | `977818bcbf5b43d68b52e82dfe6033dacad2a8d339c5d2f74573b75db9882641` |
| `images/raw/.gitkeep` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `images/web/.gitkeep` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `scripts/check_images.py` | 2392 | `b064010612aeed817706322420bf55eb0bc25e24b0ff8ea5172569a24c831a26` |
| `scripts/make_manifest.py` | 1784 | `198d51f6cb336c8734ea9871bdd46e6781f75e091d3ae41c7579bd9d712fcaaa` |

### `twiggy_gate1_ref` (`twiggy_gate1.zip`)
- Size: 96151 bytes | SHA-256: `2c0e68a351f70358bbfd18e7fe45fdf6b2495b4a2a84ce9b88919305807901bb`
- Extracted to: `docs/reference/twiggy_gate1_ref/`

| Archive Member | Size (bytes) | SHA-256 |
|---|---:|---|
| `.gitignore` | 18 | `8fb203ea1d8e35c9bd74b7b1846a14db97e219508a7ccf0df03c528ec9a1f057` |
| `README.md` | 306 | `6aeba574416a72f205a6dd3d7711e625c422ad80eff43ab4c5c5667cd14594c6` |
| `app/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `app/db.py` | 146 | `5c1a0b42fcfda3cfc255ac1752d852f45e813f15ca8726802688a76bc7aab5c2` |
| `app/main.py` | 3204 | `1ecc2531282e96c1eba7b4625c04601facd7f13f9fef968d215ab2cacc0297b4` |
| `app/ontology.json` | 416 | `cc32908a1e652e76e97e44ab84543960f16d45f684c4f5c141e618b793170efc` |
| `app/policy.py` | 861 | `6ac19281d9d5bf241c9a92b670dc91c8cfb3cb8c5b365db139835b9a46d36c4d` |
| `app/schema.sql` | 1404 | `83915201a394d01c276e77b5f4d50f3b98aaae6af03cdf592492be287c0fc88c` |
| `app/search.py` | 2843 | `f052f3cebd0244199097894841b4e002339e21ec4bc684634b94515a7b9bb8c7` |
| `app/seed.py` | 2083 | `d86741d68994659f4e924269c3e7b8f19dcb65a1ed1a2326b8429ae0b7eb2a8e` |
| `dataset/README.md` | 1438 | `15ee2593a9cf02bf73914b46c2cd5a4428fb03dbbb85daa2b59443a3c3c320b2` |
| `dataset/dishes.csv` | 191365 | `ed8fe10bc0f576be5444e81fe093d5c9e68ee53c09640669550bb54640b92f95` |
| `dataset/dishes.json` | 720446 | `c83e1dea36bc499cc46e5b01205694a7c3315d16720ab6caea08b3ed15b15c23` |
| `dataset/intents.json` | 8788 | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |
| `dataset/restaurants.csv` | 16460 | `49dd90a100c5cab710b88e5e828d7276fa050f7d9f3ebf842f0caca1d6814dd8` |
| `dataset/restaurants.json` | 35463 | `4b5456c2fc5d90e8f641a93bf0ed376503597e3eab25f3b7b5b1142235eaed08` |
| `requirements.txt` | 100 | `beaaeddb1584152c9551da13c310082e90470c0c2c5e4d8c7ced4d637833f41c` |
| `tests/test_gate1.py` | 3064 | `8ddec0cb30f5cb38b69f0776b4d5e168ecc7ed96f55d2210fd9d43386e1d70af` |

### `twiggy_step1a_ref` (`twiggy_step1a.zip`)
- Size: 113440 bytes | SHA-256: `df6fdafd55608d072bb512e22b3f5c83aaf0cab62e0112989c91ed1a908da9f9`
- Extracted to: `docs/reference/twiggy_step1a_ref/`

| Archive Member | Size (bytes) | SHA-256 |
|---|---:|---|
| `.gitignore` | 18 | `8fb203ea1d8e35c9bd74b7b1846a14db97e219508a7ccf0df03c528ec9a1f057` |
| `README.md` | 475 | `d32765c0ea8d0f56a06e32a1497efb4ae10143335c7e16297b44e5eddc0f7462` |
| `app/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `app/db.py` | 511 | `44fd33dd0562aea63612dcec8ef31241246cd97086285c366abcd68013066e6a` |
| `app/main.py` | 4047 | `73739d74804bf732b101bac3bdc3605340a8c998598b9767a02ad86a067402ec` |
| `app/ontology.json` | 416 | `cc32908a1e652e76e97e44ab84543960f16d45f684c4f5c141e618b793170efc` |
| `app/policy.py` | 861 | `6ac19281d9d5bf241c9a92b670dc91c8cfb3cb8c5b365db139835b9a46d36c4d` |
| `app/schema.sql` | 1404 | `83915201a394d01c276e77b5f4d50f3b98aaae6af03cdf592492be287c0fc88c` |
| `app/search.py` | 3065 | `b07004f81386b54cfe2be5f66225acf456bc9fc4413b4fb5e5f0489b91951277` |
| `app/seed.py` | 2083 | `d86741d68994659f4e924269c3e7b8f19dcb65a1ed1a2326b8429ae0b7eb2a8e` |
| `dataset/README.md` | 1438 | `15ee2593a9cf02bf73914b46c2cd5a4428fb03dbbb85daa2b59443a3c3c320b2` |
| `dataset/dishes.csv` | 191365 | `ed8fe10bc0f576be5444e81fe093d5c9e68ee53c09640669550bb54640b92f95` |
| `dataset/dishes.json` | 720446 | `c83e1dea36bc499cc46e5b01205694a7c3315d16720ab6caea08b3ed15b15c23` |
| `dataset/intents.json` | 8788 | `9135aee90a94cc974c912253203610d96d07e3c94f9afa4b1b42bd012df0a2bc` |
| `dataset/restaurants.csv` | 16460 | `49dd90a100c5cab710b88e5e828d7276fa050f7d9f3ebf842f0caca1d6814dd8` |
| `dataset/restaurants.json` | 35463 | `4b5456c2fc5d90e8f641a93bf0ed376503597e3eab25f3b7b5b1142235eaed08` |
| `docs/ARCHITECTURE_REVIEW.md` | 9286 | `a8ef9261d7b51b9ea32ea6cb55734f7781fd0c2b5129bee70fa2a5e6ea1e4bce` |
| `docs/BUILD_PLAN.md` | 4369 | `1ad63e18f48c4bf35181950495d6a020095f8ba769739aef2df768aefdd626ac` |
| `docs/STATUS.md` | 840 | `1d3c26cbc2b265a002df3b4f50e80112ba57ffdd662b3162c463a3b2637c2acb` |
| `docs/TRACEABILITY.md` | 21082 | `a96d73dcd0e49fa49f2fa33711b624d1d50e1e6cebb623b9814e31cb2ed8e89b` |
| `requirements.txt` | 120 | `c3bf0cbc46fdcb28d21f5bb2c4bf51c7797e4657e7ecff1445a5f4e874733418` |
| `tests/test_gate1.py` | 3064 | `8ddec0cb30f5cb38b69f0776b4d5e168ecc7ed96f55d2210fd9d43386e1d70af` |
| `tests/test_step1a.py` | 1732 | `922114f4a6a02f17a065f4c679783f9b6c6daae9fa16bb1cdf0433e33aa11e5a` |

## 4. Source-Reported Status vs Actual Repository Status (Phase 0 Baseline)

- **Reported in older source docs (`BUILD_PLAN (1).md` / `FEATURE_CATALOGUE.md` / `twiggy_step1a.zip`):** Claimed Gate 1 / Step 1a prototype built locally with 13–17 passing tests on local Postgres.
- **Actual active repository status (`TWIGGY/`):**
  - Database & Neon setup: Linked to Neon project `withered-pond-65275481` (`production` branch), SQLAlchemy sync/async + Alembic migrations scaffolded (`backend/app/db/`, `backend/migrations/`), verified with `SELECT 1` (`test_db_connection.py`, 3 passed).
  - LLM config & adapter: `backend/app/core/config.py` + `backend/app/agent/llm_adapter.py` configured with `gemini-3.5-flash-lite` primary / `gemini-3.1-flash-lite` fallback and key failover (`test_llm_adapter.py`, 3 passed).
  - **Product features (Commerce API, schema migrations, seed importer, auth/eval token, search, cart/orders, MCP `/mcp`, Genie agent, frontend S01–S21, 46 dish images, evals):** Not yet implemented in the active repository (aside from the un-integrated reference snapshots in `docs/reference/twiggy_gate1_ref/` and `docs/reference/twiggy_step1a_ref/`).
