---
"python-slack-sdk": patch
---

`SignatureVerifier.is_valid` now returns `False` for a malformed timestamp, signature or body instead of raising.
