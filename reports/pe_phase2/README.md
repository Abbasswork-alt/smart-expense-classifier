# Phase 2 collection and labeling plan

Use this kit to prepare a development set and a separate blind set for Violet's Purchase ensemble. The existing 560 category notes and 124 complete notes remain regression benchmarks. The first collection milestone is 15 independently contributed development notes, five per language group. Count them toward the targets below once reviewed.

## Collection targets

| Note type | Per language, development | Per language, blind | What it measures |
|---|---:|---:|---|
| Single completed purchase | 28, four per category | 28, four per category | Category accuracy and macro-F1 across all seven labels |
| Multiple completed purchases | 8 | 8 | Purchase count, ordering and attachment of money to items |
| No completed purchase | 4 | 4 | False purchase creation |
| Total across all three languages | 120 | 120 | 240 notes overall |

Use English, Lebanese Arabic, and naturally mixed Arabic–English. A brand name alone need not make a note mixed. Include ordinary typos, colloquial spellings, code-switches and amounts in words where contributors naturally use them. Seek several writers in each language group. Record missing coverage and recruit additional writers to fill gaps. Four examples per category-language cell makes this a pilot: a single error moves that cell by 25 percentage points. Report counts with every percentage. The balanced sample measures performance under this design and does not estimate everyday category prevalence.

## Collect without suggesting the answer

Give contributors this invitation: “Write a few short notes the way you would type them on your phone. Think of real, recent situations. You can describe buying one thing, paying for several things, or mentioning something you considered buying or got refunded for. Use your usual language, spelling, and abbreviations. Include a price only if you normally would. Leave out names, account details and identifying references.”

The collector uses [intake.csv](intake.csv) for redacted text. Assign opaque writer and note IDs. Keep the original wording and order, including spelling variation. Record provenance as `independent` for a contributor's own real event, `human_authored` for an invented scenario, or `assistant_authored` for generated material. A translation or paraphrase inherits the source family and is tagged as a variant in collection_notes. Report authored examples separately. Fill the primary blind set with independent contributions. Leave gaps visible until independent notes arrive.

## Label before inference

Two reviewers independently fill one row per note in separate copies of [labels.csv](labels.csv), using opaque reviewer IDs. Use the seven labels in [the project rules](../../labeling_rules.md). Review the exact note in its original language. A Lebanese speaker should resolve dialect, Arabizi, and code-switching disputes. Ask contributors about intended meanings only after recording both text-only readings. Keep any clarification separate from the note the model will receive.

In `expected_rows_json`, enter a JSON array in purchase mention order. Each row has `item` (a verbatim identifying phrase), `category`, `amount` (a number or null), and `currency` (a currency code or null). A formatting example for a fictional purchase is `[{"item":"notebook","category":"Shopping","amount":3,"currency":"USD"}]`. Use `[]` when there is no completed purchase by the writer. A blank field means labeling is pending. Keep this formatting example out of the collection.

Label each purchase separately, including two purchases with the same category. Use the writer's stated share or corrected final total when clear. A count and explicit unit price can determine a total. With no determinable amount or currency, use null for that field. A missing amount alone does not make a purchase ambiguous. Do not infer currency from the writer's location. Mark refunds, future plans, questions, free items and third-party payments as no purchase when no completed expense by the writer is also present.

The adjudicator compares both ordered arrays, including count and money, and records the agreed answer in a third labels file with status `agreed` or `adjudicated`. Ignore differences in item wording that identify the same purchase. Mark genuinely unresolved meanings `ambiguous`, retain both readings and report their count outside the primary exact-match denominator. Apply that decision before predictions. For a completed but unspecified payment, the existing Other rule can still give a determinate category.

## Assign and freeze

1. Give each event or related scenario a family ID. An English translation, an Arabic paraphrase and a typo variant of one event share that ID. Group real recurring descriptions of the same event and recognizable authored templates. Sharing only a category or common item does not make two independent purchases a family.
2. Assign whole writers to development or blind collection where feasible. Keep every family within one partition, even across writers and languages. If assignments conflict, move the connected group together or collect a replacement. Keep future training families separate from both evaluation partitions.
3. Screen normalized exact matches and review near matches against PE training inputs, prior benchmark versions, regression cases, and the other partitions. Use translations to search likely cross-language overlaps. Record exclusions and unresolved provenance. The existing authentic benchmark script offers overlap-screening logic for legacy single-category inputs. Its scorer and one-event schema do not evaluate PE's ordered purchase outputs.
4. Keep blind intake and labels with a designated human custodian outside the working checkout. Only that custodian inspects blind content for coverage, overlap and adjudication. Share aggregate counts and SHA-256 digests with the project. Freeze each finalized intake and labels file with PowerShell `Get-FileHash -Algorithm SHA256 -LiteralPath <file>`. Record the label-rule version, writer and family counts, exclusions and unresolved cases alongside the hashes.
5. During development, score only frozen development rows through `analyze(note, "purchases")`. For single-purchase category accuracy require exactly one row with the expected label. For complete-note accuracy compare the full ordered (category, amount, currency) list, including empty lists. Report false purchases among negative notes separately. Compare baseline and candidate on identical notes. Keep blind data sealed until one candidate and the acceptance criteria are frozen.

The collector and reviewers supply the independent notes and gold labels. The assistant can organize redacted development notes, check consistency and overlap, and keep authored diagnostic examples separate. The first 15-note batch tests the collection and labeling workflow. It is too small to select a model.
