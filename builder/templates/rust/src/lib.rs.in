pub mod locales;

use locales::MIXED;
use std::collections::hash_map::RandomState;
use std::collections::BTreeMap;
use std::hash::BuildHasher;

#[derive(Clone, Copy)]
pub enum Gender {
    Any,
    Male,
    Female,
    Unisex,
}

#[derive(Default, Debug, PartialEq, Eq)]
pub struct Stats {
    pub male: usize,
    pub female: usize,
    pub unisex: usize,
    pub first: usize,
    pub last: usize,
}

type Row<'a> = [Vec<&'a str>; 4];
type Result<T> = std::result::Result<T, &'static str>;

struct Random(u64);

impl Random {
    fn draw(&mut self, size: usize) -> usize {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        ((z ^ (z >> 31)) % size as u64) as usize
    }
}

fn size(row: &Row, gender: Gender) -> usize {
    match gender {
        Gender::Any => row[..3].iter().map(Vec::len).sum(),
        _ => row[gender as usize - 1].len(),
    }
}

fn render(name: &str, ascii: bool) -> &str {
    match name.split_once('~') {
        Some((_, folded)) if ascii => folded,
        Some((native, _)) => native,
        None => name,
    }
}

pub struct Faker<'a> {
    rows: BTreeMap<&'a str, Row<'a>>,
    rng: Random,
}

impl Default for Faker<'static> {
    fn default() -> Self {
        Self::new()
    }
}

impl Faker<'static> {
    pub fn new() -> Self {
        Self::from_data(include_str!("lite.tsv")).expect("invalid bundled dataset")
    }
}

impl<'a> Faker<'a> {
    pub fn from_data(data: &'a str) -> Result<Self> {
        let mut rows = BTreeMap::new();
        for line in data.lines() {
            let mut fields = line.split('\t');
            let code = fields.next().ok_or("missing locale")?;
            let mut row: Row = Default::default();
            for group in &mut row {
                let field = fields.next().ok_or("missing group")?;
                if !field.is_empty() {
                    group.extend(field.split('|'));
                }
            }
            if code.len() != 2
                || fields.next().is_some()
                || size(&row, Gender::Any) == 0
                || row[3].is_empty()
                || rows.insert(code, row).is_some()
            {
                return Err("malformed locale");
            }
        }
        if rows.is_empty() {
            return Err("empty dataset");
        }
        Ok(Self {
            rows,
            rng: Random(RandomState::new().hash_one(0_u64)),
        })
    }

    pub fn locales(&self) -> Vec<&'a str> {
        self.rows.keys().copied().collect()
    }

    pub fn stats(&self, code: &str) -> Result<Stats> {
        let mut stats = Stats::default();
        for (&key, row) in &self.rows {
            if code == MIXED || code == key {
                stats.male += row[0].len();
                stats.female += row[1].len();
                stats.unisex += row[2].len();
                stats.last += row[3].len();
            }
        }
        stats.first = stats.male + stats.female + stats.unisex;
        if stats.first == 0 {
            Err("unknown locale")
        } else {
            Ok(stats)
        }
    }

    fn select(&mut self, code: &str, gender: Gender) -> Result<&'a str> {
        if code != MIXED {
            let (&key, row) = self.rows.get_key_value(code).ok_or("unknown locale")?;
            return (size(row, gender) > 0).then_some(key).ok_or("empty group");
        }
        let eligible: Vec<_> = self
            .rows
            .iter()
            .filter(|(_, row)| size(row, gender) > 0)
            .map(|(&key, _)| key)
            .collect();
        if eligible.is_empty() {
            return Err("empty group");
        }
        Ok(eligible[self.rng.draw(eligible.len())])
    }

    pub fn first_name(&mut self, code: &str, gender: Gender, ascii: bool) -> Result<&'a str> {
        let key = self.select(code, gender)?;
        let row = &self.rows[key];
        let mut offset = self.rng.draw(size(row, gender));
        let mut group = (gender as usize).saturating_sub(1);
        while offset >= row[group].len() {
            offset -= row[group].len();
            group += 1;
        }
        Ok(render(row[group][offset], ascii))
    }

    pub fn last_name(&mut self, code: &str, ascii: bool) -> Result<&'a str> {
        let key = self.select(code, Gender::Any)?;
        let last = &self.rows[key][3];
        Ok(render(last[self.rng.draw(last.len())], ascii))
    }

    fn pair(&mut self, code: &str, gender: Gender, ascii: bool) -> Result<(&'a str, &'a str)> {
        let key = self.select(code, gender)?;
        Ok((
            self.first_name(key, gender, ascii)?,
            self.last_name(key, ascii)?,
        ))
    }

    pub fn full_name(&mut self, code: &str, gender: Gender, ascii: bool) -> Result<String> {
        let (first, last) = self.pair(code, gender, ascii)?;
        Ok(format!("{first} {last}"))
    }
}
