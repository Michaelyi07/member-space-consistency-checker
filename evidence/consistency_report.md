# Business data consistency report

- generated_at (UTC): 2026-12-08T05:46:44.199364+00:00
- rules executed: 13 / disabled: 0

| rule | violating rows | first ids (ascending, max 20) |
|---|---|---|
| amount_nonnegative_int | 1 | b4b20fbe-0b04-4fe9-8d98-55361c7f33f0 |
| line_sum_matches_master | 3 | 021576c2-fbc4-48b6-85cd-551784fc3d2f, b4b20fbe-0b04-4fe9-8d98-55361c7f33f0, beccd59f-98b0-43d3-825f-bf13e6eb762c |
| currency_allowed | 1 | 021576c2-fbc4-48b6-85cd-551784fc3d2f |
| registration_count_matches | 2 | 0cb37b32-119b-4e7c-a5e8-432da4fb2aaa, de7ec40e-5c24-4abe-af7c-85cff791b1d2 |
| waitlist_count_matches | 1 | 29f6ced9-13f4-468d-b663-e7a6cbdfdbf2 |
| remaining_slots_nonnegative | 1 | 6b4dc6c0-18ed-4a9f-bf54-e6d53e0f56f8 |
| opportunity_status_allowed | 1 | f150f55c-7585-444c-9935-93fa45a803a9 |
| transition_allowed | 1 | 9eb65314-f575-469d-bd03-de0659a91cef |
| no_followup_after_close | 1 | 22f2718b-be2a-47bf-bb38-af12b372e021 |
| registration_refs_exist | 1 | 6180ed23-e487-4838-afb6-c464396061cb |
| opportunity_company_exists | 1 | bdad6545-8db0-4782-962d-d645dd5ce225 |
| soft_deleted_contact_not_active | 1 | 220d217e-3c15-4a7a-a649-982ebdd831ec |
| created_before_updated_and_event_window | 1 | 2e3e680d-9cab-42ba-b46f-704bd80972bc |
