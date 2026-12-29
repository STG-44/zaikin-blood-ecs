//! Serial Rust reference for the measured subset of zecs. No external crates.
use std::hint::black_box;
use std::time::Instant;

const N: usize = 1_000_000;
const STEPS: usize = 64;

#[derive(Clone, Copy, Debug, PartialEq)]
struct V3 {
    x: f32,
    y: f32,
    z: f32,
}

#[derive(Clone, Copy)]
struct Slot {
    generation: u32,
    alive: bool,
}

#[derive(Clone, Copy)]
struct Entity {
    index: u32,
    generation: u32,
}

struct Pool {
    sparse: Vec<u32>,
    owners: Vec<u32>,
    values: Vec<V3>,
}

impl Pool {
    fn new(n: usize) -> Self {
        Self {
            sparse: Vec::with_capacity(n),
            owners: Vec::with_capacity(n),
            values: Vec::with_capacity(n),
        }
    }

    fn put(&mut self, id: u32, value: V3) {
        let slot = id as usize;
        while self.sparse.len() <= slot {
            self.sparse.push(0);
        }
        let row = self.sparse[slot];
        if row != 0 {
            self.values[row as usize - 1] = value;
            return;
        }
        self.values.push(value);
        self.owners.push(id);
        self.sparse[slot] = self.values.len() as u32;
    }

    fn row(&self, id: u32) -> usize {
        self.sparse.get(id as usize).copied().unwrap_or(0) as usize
    }
}

struct World {
    slots: Vec<Slot>,
    positions: Pool,
    velocities: Pool,
}

impl World {
    fn new(n: usize) -> Self {
        Self {
            slots: Vec::with_capacity(n),
            positions: Pool::new(n),
            velocities: Pool::new(n),
        }
    }

    fn spawn(&mut self) -> Entity {
        let index = self.slots.len() as u32;
        self.slots.push(Slot { generation: 1, alive: true });
        Entity { index, generation: 1 }
    }

    fn contains(&self, e: Entity) -> bool {
        self.slots.get(e.index as usize)
            .is_some_and(|slot| slot.alive && slot.generation == e.generation)
    }

    fn step(&mut self, dt: f32) -> u64 {
        let mut count = 0;
        for i in 0..self.velocities.values.len() {
            let n = self.positions.row(self.velocities.owners[i]);
            if n != 0 {
                let p = &mut self.positions.values[n - 1];
                let v = self.velocities.values[i];
                p.x += dt * v.x;
                p.y += dt * v.y;
                p.z += dt * v.z;
                count += 1;
            }
        }
        count
    }
}

fn initial(i: usize) -> V3 {
    V3 { x: (i % 251) as f32, y: (i % 193) as f32, z: (i % 151) as f32 }
}

fn speed(i: usize) -> V3 {
    V3 { x: (i % 7) as f32 - 3.0, y: (i % 5) as f32 - 2.0, z: (i % 3) as f32 - 1.0 }
}

fn main() {
    let mut world = World::new(N);
    for i in 0..N {
        let e = world.spawn();
        assert!(world.contains(e));
        world.positions.put(e.index, initial(i));
        if i % 4 != 0 {
            assert!(world.contains(e));
            world.velocities.put(e.index, speed(i));
        }
    }
    let mut visits = 0;
    let start = Instant::now();
    for _ in 0..STEPS {
        visits += world.step(0.25);
    }
    let checked = black_box(visits);
    let elapsed = start.elapsed().as_nanos();

    assert_eq!(checked, 48_000_000);
    let mut sum = 0.0_f64;
    for i in 0..N {
        let e = Entity { index: i as u32, generation: 1 };
        assert!(world.contains(e));
        let p = world.positions.values[world.positions.row(e.index) - 1];
        let v = speed(i);
        let b = initial(i);
        let t = if i % 4 == 0 { 0.0 } else { 16.0 };
        assert_eq!(p, V3 { x: b.x + t * v.x, y: b.y + t * v.y, z: b.z + t * v.z });
        sum += p.x as f64 + 3.0 * p.y as f64 + 7.0 * p.z as f64;
    }
    println!("{elapsed} {checked} {}", sum as u64);
}
