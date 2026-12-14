---
name: structural-code-search
description: Find syntax-aware Python, C++, CUDA host and JavaScript patterns with ast-grep.
---

Select the grammar explicitly and start with a read-only match, for example `ast-grep run --lang python -p '$T.cpu()' src`. Use the C++ grammar on host-side CUDA calls via stdin for .cu files. Inspect aliases, macros and enclosing operations before inferring synchronization or transfer cost. The toolkit checkout contains matrix, transfer and deprecated API patterns in tools/README.md.
