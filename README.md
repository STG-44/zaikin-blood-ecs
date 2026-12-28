# ZAIKIN Blood ECS

A data-oriented entity component system for Blood, exploring compact component storage and predictable scheduling.

**Status: planning / pre-alpha.** Implementation and performance are not yet verified; this repository establishes the design and initial backlog. This is an independent community project, not an official Blood project.

## Planned scope

- Generational entity handles; safe allocation, despawn and stale-handle rejection.
- Archetype or sparse-set storage selected through experiments; queries and deferred structural edits.
- Declare read/write access and build a conflict-aware scheduler; parallel execution only after soundness checks.

## Roadmap

- [ ] Validate Blood ownership, generics and allocator capabilities with small prototypes.
- [ ] Implement entity lifecycle, typed components and a serial query/update loop.
- [ ] Compare sparse-set and archetype storage, then add deferred commands and change tracking.
- [ ] Implement dependency-aware scheduling, parallelism and rigorous concurrency tests.

## First milestone: Prototype entity IDs, component storage and single-threaded iteration

- [ ] Compile with a pinned Blood toolchain and record build/test commands.
- [ ] Test spawn, despawn, generation rollover policy and stale-handle rejection.
- [ ] Store Position and Velocity and run an update system; validate results on deterministic input.
- [ ] Measure one million entities only after correctness, report actual memory/time and compare the equivalent Rust workload.

## Boundaries

No renderer or parallel scheduler in the initial milestone; no claims of memory safety beyond verified invariants.

## Ecosystem

Planned dependencies or comparison partners: [ZAIKIN Blood Benchmarks](https://github.com/STG-44/zaikin-blood-benchmarks).

Other projects: [ZAIKIN Blood Math](https://github.com/STG-44/zaikin-blood-math) · [ZAIKIN Blood Benchmarks](https://github.com/STG-44/zaikin-blood-benchmarks) · [ZAIKIN Blood Vulkan](https://github.com/STG-44/zaikin-blood-vulkan) · [ZAIKIN Blood Assets](https://github.com/STG-44/zaikin-blood-assets) · [ZAIKIN Blood Physics](https://github.com/STG-44/zaikin-blood-physics) · [ZAIKIN Blood Engine](https://github.com/STG-44/zaikin-blood-engine).

## Development and contributing

- English documentation and issue discussions are preferred for international contributors.
- Linux x86-64 is the first target; other platforms are goals, not confirmed support.
- Pin and document the actual Blood toolchain before introducing code. Keep source, tests, examples and benchmark results reproducible.
- Every change should include tests or a clear validation plan. Report compiler bugs with minimal reproductions and version information; do not publish secrets or third-party code without permission.
- Prefer simple, measurable implementations and small reviewed commits. Track experimental API changes explicitly.

## License

MIT — see [LICENSE](LICENSE).
