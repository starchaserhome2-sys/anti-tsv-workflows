# The release desk on the next shift

A developer submits an observer repair at the end of a shift. The acknowledgment is lost and the TestOps receipt arrives late. Meanwhile a reviewer returns the otherwise passing change and another developer submits older bytes. Can the owner tell what actually passed?

Read the [editable desk](legacy_desk.py) first. A submission saves the whole JSON form and adds a request to a queue. Sign-off tests whether the checklist contains a failure. Follow those two functions through the [handoff scenarios](handoffs.py). The lab runs the same release decisions against the role-bound MCP endpoints, with a fresh process on every call.

| Incident | Observable failure in the editable ticket | Evidence to inspect in the lab report |
| --- | --- | --- |
| Someone widens the edit scope | An edit to the ticket redirects the work to the reference file. A file alias continues to identify the candidate even if its contents change. | The frozen requirement, verifier digest and two refused inputs. The work order stays at revision 1. |
| The submitter retries | One acknowledgment is lost and the same candidate appears twice in the TestOps queue. | A retry returns the original snapshot. A different digest with the same operation ID produces an explicit conflict. |
| The author signs off | The ticket accepts any name supplied by the caller. | The developer endpoint refuses both independent verification and the owner's disposition. The dossier still names TestOps. |
| The receipt arrives late | An empty list contains no failures, so sign-off succeeds. | The missing receipt yields `UNRESOLVED`. TestOps subsequently runs the local verifier on the exact custom `fake_config.py`. The verified receipt records its candidate revision. |
| The reviewer returns a green build | The owner's sign-off ignores the return recommendation. | A blank rationale and an attempted override both fail. The recorded reason accompanies the handoff back to the developer. |
| A new candidate inherits green checks | The checklist survives a change of candidate bytes. | The replacement has a different SHA-256. The superseded reviewer cannot endorse it. The independent verifier catches the defective seed. |
| A new shift needs the original evidence | The last saved form has no earlier receipt to inspect. | The accepted dossier reaches revision 19. The default view begins at revision 4. A fresh reviewer retrieves the unresolved receipt at revision 3, and retrying the original commission recovers revision 1. |
| Two developers start on revision 1 | Both saved copies report success, and the last save overwrites the other candidate's queue entry. | Two independent developer processes compete on one revision. The evidence identifies which candidate persisted and which caller was told to re-read. |

The lab retains `editable-ticket.json`, `concurrent-ticket.json` and `shift-workspace/fake_config.py` when you keep its output directory. The two independent case identifiers are `desk-shift` and `desk-concurrent`. The second case deliberately ends with the winning candidate submitted to TestOps, so an employer can resume the handoff from that revision.
