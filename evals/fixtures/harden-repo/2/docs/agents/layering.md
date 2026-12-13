# Layering

`src/core` is the inner layer. It must never import from `src/api`. `src/api` may import
from `src/core`. If core needs something that lives in the API layer, pass it in as an
argument.
