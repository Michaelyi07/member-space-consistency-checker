# Business data consistency report

- generated_at (UTC): 2026-12-08T05:58:13.542872+00:00
- rules executed: 13 / disabled: 0

| rule | violating rows | first ids (ascending, max 20) |
|---|---|---|
| amount_nonnegative_int | 1 | 33867c62-f509-489f-9b9b-ae1298950d68 |
| line_sum_matches_master | 3 | 0b0aa2f7-ce8f-4385-96b3-1fd54534b3d0, 2d7f430e-3247-4722-b011-03c4c4255375, 33867c62-f509-489f-9b9b-ae1298950d68 |
| currency_allowed | 1 | 0b0aa2f7-ce8f-4385-96b3-1fd54534b3d0 |
| registration_count_matches | 1 | 20de1fe8-7b64-4b12-8440-883fe6557e40 |
| waitlist_count_matches | 1 | 37580b0e-5590-48fb-b956-a9d2414e3580 |
| remaining_slots_nonnegative | 1 | 4e9a27ff-d874-4a39-b25f-e3e0df262c8e |
| opportunity_status_allowed | 1 | 4a093f86-b647-49a6-a4b0-fd643962509e |
| transition_allowed | 1 | 34d87491-78c9-4473-8c28-5a024e4eb611 |
| no_followup_after_close | 1 | 12bf1d9c-7f0e-4eab-85c0-2e42607bd303 |
| registration_refs_exist | 1 | 040db488-1fff-4304-a8d5-679731e77d81 |
| opportunity_company_exists | 1 | b458d182-26ce-4fba-8522-29f775c3870b |
| soft_deleted_contact_not_active | 1 | d43c44d5-ccb4-4865-b9ba-ab8ce2969212 |
| created_before_updated_and_event_window | 1 | e82c3a2a-ab24-4b3e-9496-ad0058321c55 |
