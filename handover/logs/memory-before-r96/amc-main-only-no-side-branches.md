---
name: amc-main-only-no-side-branches
description: For AMC the user wants all work committed on main with no other
  branches, so a fresh clone of main is complete
metadata:
  node_type: memory
  type: feedback
  originSessionId: sess_75dbaddb-edee-4e0e-99f3-390fddebf949
---

On 2026-12-11 the user told me, after I had put the autonomous AMC work on a side branch `auto-dev`: "làm mọi thứ trên nhánh main nhé ko làm sang nhánh sang tạo nhánh khác nhé. để sau chỉ có nhánh main là chính đầy đủ chuẩn để sau ai clone thì clone main là đc".

**Why:** they want one complete, standard branch so that anyone who clones later only needs `main`; a side branch strands work. This matches the project's own `AGENTS.md` ("Work directly on `main`").

**How to apply:** commit AMC work directly on `main` and never create feature branches for it. I fast-forwarded `main` and deleted `auto-dev` the same day (commit `d110c12`). The instruction is about branches, not about publishing: pushing to GitHub stays something I do only when asked ([[amc-project-location-and-env-caveats]]).
