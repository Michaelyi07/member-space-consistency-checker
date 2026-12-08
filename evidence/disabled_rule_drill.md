# Business data consistency report

- generated_at (UTC): 2026-12-08T05:58:35.428081+00:00
- rules executed: 12 / disabled: 1

| rule | violating rows | first ids (ascending, max 20) |
|---|---|---|
| amount_nonnegative_int | 1 | 646049af-879a-47c4-97e3-e4ac0d7ad4a6 |
| line_sum_matches_master | 3 | 25118365-e262-40fc-a566-1479aee45370, 646049af-879a-47c4-97e3-e4ac0d7ad4a6, baa23056-d38c-4936-ac07-120fe040a1f8 |
| currency_allowed | 1 | 25118365-e262-40fc-a566-1479aee45370 |
| waitlist_count_matches | 1 | b192069d-88d3-4231-bd4c-f41968f54953 |
| remaining_slots_nonnegative | 26 | 02ace06f-88bc-4853-9a68-99207f1ca151, 06914a1e-6240-44ac-a01b-545f9bbcf2ce, 098a0ff2-e0cb-4648-b2eb-37e5e1466150, 0bc938da-0ed6-4f50-bbd3-14ea792d6b62, 11933acf-b889-4f2a-be34-4f2722471dbb, 18722087-de0a-46a7-915f-2f5ccbba4df9, 1dae5cc9-fc60-4eef-82f0-69decdbb586e, 254985ca-6df6-48ca-baab-52f28fd95997, 275c6eb3-0baf-4132-aca2-c2612b37e4b5, 295a22cd-3221-403d-80ae-abd8539c5a2a, 3aaeb3c8-7cee-40e0-8944-3c87ee9612f7, 3ba7b839-ff34-4cc0-85d8-46f1804414cf, 426ae337-5c45-4572-9ea1-07faaa4323ad, 539e407d-ac03-41b2-a3d8-a7bbcbc6849a, 70522f16-93f9-412c-b969-5d75cd85fc61, 7d9b5068-31ca-4e8a-bb60-5a941037d91f, ad375d03-1e14-4a4b-a607-d487c764e88c, b798d4b4-cf70-4205-a154-79074f934265, bbd3fe18-481a-4a62-a9f2-0b28844a478c, c1ac77b3-afc6-40c2-b47c-87a9d1bbe8d8 |
| opportunity_status_allowed | 1 | 0f34610e-2999-4063-afc0-a3498d2645a3 |
| transition_allowed | 1 | 95b2c3bb-c523-40d3-b588-6ff9e4a88182 |
| no_followup_after_close | 1 | e7fee98d-537e-47c0-bd49-a5c219ac2306 |
| registration_refs_exist | 1 | 91dc2e6b-f6cc-488e-a0b7-f593397168ec |
| opportunity_company_exists | 1 | 4918c61f-0aa8-4f60-97c8-56339bc0c8ac |
| soft_deleted_contact_not_active | 1 | 2a831f84-4bd2-4923-b9d4-7e1a4001ef4d |
| created_before_updated_and_event_window | 1 | 45c3ca6b-f1d4-42b4-8b85-365e3973f0a0 |
