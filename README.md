# ZAIKIN Blood ECS

`zecs` is a single-threaded motion prototype for [Blood 0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25).
Give an entity a position, a velocity, both or neither. Only entities with both components move.
The core library requires no host capabilities or external packages.

The public components are currently fixed to `Position` and `Velocity`. There is no user-defined
component registry, parallel scheduler, collision solver or renderer.

## Try it

Use Linux x86-64, Blood 0.0.25, Git and Clang 16+. Run from the repository root.

```sh
blood check
blood test --engine vm
blood test --engine native --release
```

To use the prototype in another project, add the following entry to the `deps` list in
`package.blood`, then run `blood pkg lock` and commit your lockfile.

```blood
Dep {
    name: "zecs"
    source: .Git {
        url: "https://github.com/STG-44/zaikin-blood-ecs.git"
        rev: "84b9e5b9af3b0e1d08772160dfccb6a6c07b00be"
        path: "ecs"
    }
}
```

[This external package test](examples/scene/instances_tests.blood) shows how to spawn, update and remove an entity.

```blood
namespace scene

test "moving one instance leaves a second instance at its origin" {
    let world = zecs.World.new()
    let id = world.spawn()?
    let other = world.spawn()?
    let origin = zecs.Position { x: 1.0, y: 0.0, z: 0.0 }
    assert world.set_position(id, origin)
    assert world.set_position(other, origin)
    assert world.set_velocity(id, zecs.Velocity { x: 4.0, y: 0.0, z: 0.0 })
    assert world.step(0.25) == 1
    let .Some(p) = world.position(id) else { assert false; return }
    let .Some(q) = world.position(other) else { assert false; return }
    assert p.x == 2.0 && q.x == 1.0
    assert world.despawn(id)
    assert !world.contains(id) && world.contains(other)
}
```

## Two instances of one Blender model

[The example](examples/scene/main.blood) imports an original shed from
[ZAIKIN Blood Assets](https://github.com/STG-44/zaikin-blood-assets/blob/6988276f0d6ab19665e25ad18441ae3016015f56/fixtures/blender-shed.gltf).
The loader uses [ZAIKIN Blood Math](https://github.com/STG-44/zaikin-blood-math/pull/2).
The application stores the geometry once and computes the local Y range. Each entity supplies a
translation. The second instance moves up at 1.5 units per second for eight 0.25-second ticks.
The example prints the translated bounds without a GPU or window.

Copy the example outside the workspace so Blood uses its own pinned dependencies.

```sh
demo=$(mktemp -d)
cp -R examples/scene "$demo/"
cd "$demo/scene"
blood pkg fetch
blood check
blood test --engine vm
blood build --release scene.main -o ./simulate
./simulate < blender-shed.gltf
```

Expected output for the supplied model

```text
scene: triangles=16 instances=2 fixed_y=[0.0,3.0] lift_y=[3.0,6.0]
```

Other GLB or self-contained glTF models can be piped into the executable. The example treats
all mesh definitions as one local asset and ignores scene node transforms. See the
[loader limits](https://github.com/STG-44/zaikin-blood-assets/blob/6359b2d7866006efe83521af634943826f563ae5/GLTF.md).

## World behavior

- `World.new()` starts empty. `World.with_capacity(n)` reserves slot and component arrays up front.
- `spawn()` returns an index and generation. Handles belong to one world. Mixing handles between
  worlds can alias an unrelated entity with the same index and generation.
- `despawn(id)` removes both components. It increments the generation before reusing the slot.
  At the final u32 generation the slot retires permanently. `spawn()` fails with `Full` if the index
  space is exhausted and no free slot remains. This does not guard against memory exhaustion.
- `set_position` and `set_velocity` insert or replace a component on a live entity. Invalid handles
  return false. The corresponding getters return `.None` for stale handles and missing components.
  The removal calls return false when nothing was removed.
- `map_moving` takes a position and velocity and returns a replacement position for each matching
  entity. `step(dt)` implements `position += velocity * dt`. Both return the number of matches.
  Coordinates and time use f32. Callers choose the units and supply finite inputs.
- Each [sparse pool](ecs/pool.blood) maps an entity slot to a dense row. A deletion fills its gap
  with the last entry and repairs the moved entry's mapping. Row order can change. The update
  scans velocity rows and checks for a position. It runs in O(number of velocities) time.

## One million entities

The [Blood program](bench/main.blood) and [Rust reference](bench/reference.rs) each create
1,000,000 entities with positions. Every fourth entity lacks a velocity. The timed region covers
64 serial updates of 750,000 moving entities at dt = 0.25. Setup, scene loading and final checks
are outside the timer. Both executables verify the 48,000,000 visits and compare every coordinate
against a closed-form result. Python independently computes the integer checksum 937965512.

Each host ran one warm-up and eight timed processes per language, alternating which language ran
first. The table gives the median time for all 64 updates, the median absolute deviation (MAD),
and the median of whole-process peak resident memory readings from GNU time.

| Linux runner | Implementation | Median | MAD | Peak RSS |
| --- | --- | ---: | ---: | ---: |
| Intel Xeon 6973P-C | Blood | 70.582 ms | 0.326 ms | 43.73 MiB |
| Intel Xeon 6973P-C | Rust | 68.717 ms | 0.196 ms | 43.96 MiB |
| AMD EPYC 9V74 | Blood | 70.936 ms | 0.568 ms | 43.73 MiB |
| AMD EPYC 9V74 | Rust | 63.249 ms | 1.218 ms | 43.94 MiB |

[Intel samples and build commands](results/motion-52289533608.json) · [AMD samples and build commands](results/motion-52289806025.json)

Blood took 2.7% and 12.2% more time than the Rust reference on these two shared runners.
The Rust code implements the measured subset only. Peak RSS includes the runtime, allocation
and validation phases. The workload uses preallocated storage and mostly sequential access.
Deletion, random lookups, parallel scaling and full game frame times remain unmeasured.

Recompute the tables from tracked data with Python 3.10+.

```sh
python3 bench/verify.py
```

To collect new samples from the repository root, use Linux with x86-64-v3 support, GNU time
at `/usr/bin/time`, Rustup and the Blood toolchain above. Run the correctness tests first.

```sh
export BLOOD_CPU=x86-64-v3
blood check
blood test --engine vm
blood test --engine native --release
rustup toolchain install 1.91.1 --profile minimal
python3 bench/run.py
```

The [harness](bench/run.py) writes `bin/measurement.json`. Keep the source revision and
machine details with any reported result. The [workflow](.github/workflows/ecs.yml) also builds
the independent example and checks its output before timing.

## Contributing

Useful next experiments include sparse random removals, user-defined component types and deferred
structural edits. Include a small regression test and show the workload behind any performance claim.
Please use English for documentation and issue discussions when possible.

## License

MIT — see [LICENSE](LICENSE).
