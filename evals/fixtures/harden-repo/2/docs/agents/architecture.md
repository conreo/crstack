# Architecture guidance

Think of the service as a hexagon. The domain sits in the middle and knows nothing about
the outside world; HTTP, storage and queues are adapters plugged into ports around it.

- Prefer composition over inheritance.
- Model each concept exactly once and give it one owner.
- Keep functions small and name them after what the business calls the thing.
- Depend on abstractions at the edges and on concrete code in the middle.
- When in doubt, write the simplest thing that could possibly work, then look at it again.
- Leave the code a little better than you found it.

Good architecture is mostly about saying no. Before you add a module, a parameter or a
layer, ask what would break if it did not exist.
