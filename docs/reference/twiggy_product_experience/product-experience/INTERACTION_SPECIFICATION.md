# Interaction specification
Rules for all controls: a write button disables and shows progress until answered; success is shown only from the server response; leaving the page does not cancel a server write, so the screen refetches on return; data is refetched on focus.

| Control | Trigger and local state | Call | Success | Failure / timeout | Repeat | Data changed |
|---|---|---|---|---|---|---|
| Search box | type, 300 ms debounce, abort older | A4 | list | keep old list, Retry | latest wins | refetch on focus |
| Filter or sort | select, stored in URL | A4/A7 | list | restore chip, error | idempotent | - |
| Add / stepper | tap, pending on that line | A9 | cart from server | revert, show reason | disabled while pending | 409 conflict asks to replace |
| Remove | tap | A9 set 0 | line gone | line stays | safe | refetch cart |
| Review order | tap | A11 | preview, timer | show blocked lines | newest revokes older | STALE: preview again |
| Order now | tap after preview | A12 | tracking | check A13 before offering retry | same order_id | show difference |
| Cancel order | confirm dialog | A15 | cancelled | show current status | safe | too late: explain |
| Send message | enter; message_id made once | A16 | streamed reply | keep text, Retry with same id | server dedupes | cart refetched after tool events |
| Stop reply | tap | abort | partial text marked stopped | - | - | completed tool actions remain and are shown |
| Mic | press; asks permission | browser | transcript in composer | text fallback | press again stops | - |
| Save profile | submit | A5 | new values | old values stay | safe | open preview revoked |
| Delete memory | confirm | A18 | removed | stays | safe | - |
| Copy invite | tap | clipboard | "Copied" after it resolves | show link to copy by hand | safe | expired link: new one |
| Logout | tap | A19 revoke | login page | stay signed in, say so | safe | - |
