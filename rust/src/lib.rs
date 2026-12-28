//! Performance-oriented scoring primitives for CricketKit.

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum DismissalKind {
    Bowled,
    Caught,
    Lbw,
    RunOut,
    Stumped,
    HitWicket,
    HitBallTwice,
    ObstructingField,
}

impl DismissalKind {
    pub fn counts_as_bowler_wicket(self) -> bool {
        matches!(
            self,
            Self::Bowled | Self::Caught | Self::Lbw | Self::Stumped | Self::HitWicket
        )
    }
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct Extras {
    pub wides: u32,
    pub no_balls: u32,
    pub byes: u32,
    pub leg_byes: u32,
    pub penalty_runs: u32,
}

impl Extras {
    pub fn validate(self) -> Result<(), &'static str> {
        if self.wides > 0 && (self.no_balls > 0 || self.byes > 0 || self.leg_byes > 0) {
            return Err("wides cannot be combined with no-balls, byes, or leg-byes");
        }
        if self.byes > 0 && self.leg_byes > 0 {
            return Err("byes and leg-byes cannot be combined");
        }
        Ok(())
    }

    pub fn total(self) -> u32 {
        self.wides + self.no_balls + self.byes + self.leg_byes + self.penalty_runs
    }
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Delivery {
    pub batter_runs: u32,
    pub extras: Extras,
    pub dismissal: Option<DismissalKind>,
    pub wicket: bool,
    pub fielder_present: bool,
    pub striker_present: bool,
    pub non_striker_present: bool,
    pub batters_crossed: bool,
}

impl Delivery {
    pub fn validate(self) -> Result<(), &'static str> {
        self.extras.validate()?;
        if self.extras.byes > 0 || self.extras.leg_byes > 0 {
            if self.batter_runs > 0 {
                return Err("byes and leg-byes cannot be combined with batter runs");
            }
        }
        if self.batters_crossed && self.dismissal != Some(DismissalKind::RunOut) {
            return Err("batters can only be marked as crossed on a run-out");
        }
        if matches!(self.dismissal, Some(DismissalKind::Caught | DismissalKind::Stumped))
            && !self.fielder_present
        {
            return Err("caught and stumped dismissals require a fielder");
        }
        if let Some(kind) = self.dismissal {
            let wide = self.extras.wides > 0;
            let no_ball = self.extras.no_balls > 0;
            let allowed = if wide {
                matches!(
                    kind,
                    DismissalKind::RunOut
                        | DismissalKind::Stumped
                        | DismissalKind::ObstructingField
                        | DismissalKind::HitBallTwice
                )
            } else if no_ball {
                matches!(
                    kind,
                    DismissalKind::RunOut
                        | DismissalKind::ObstructingField
                        | DismissalKind::HitBallTwice
                )
            } else {
                true
            };
            if !allowed {
                return Err("dismissal is not valid for this delivery type");
            }
            if !self.striker_present && !self.non_striker_present {
                return Err("a dismissal requires an identified batter");
            }
        }
        Ok(())
    }

    pub fn total_runs(self) -> u32 {
        self.batter_runs + self.extras.total()
    }

    pub fn is_legal(self) -> bool {
        self.extras.wides == 0 && self.extras.no_balls == 0
    }
}

#[derive(Debug, Clone, Copy, Default, PartialEq, Eq)]
pub struct InningsTotals {
    pub runs: u32,
    pub wickets: u8,
    pub legal_balls: u32,
}

impl InningsTotals {
    pub fn record(self, delivery: Delivery) -> Result<Self, &'static str> {
        delivery.validate()?;
        let wickets = self.wickets + (if delivery.wicket || delivery.dismissal.is_some() { 1 } else { 0 });
        if wickets > 10 {
            return Err("an innings cannot exceed ten wickets");
        }
        Ok(Self {
            runs: self.runs.checked_add(delivery.total_runs()).ok_or("run total overflow")?,
            wickets,
            legal_balls: self
                .legal_balls
                .checked_add(if delivery.is_legal() { 1 } else { 0 })
                .ok_or("legal ball total overflow")?,
        })
    }

    pub fn overs(self) -> String {
        format!("{}.{}", self.legal_balls / 6, self.legal_balls % 6)
    }

    pub fn run_rate(self) -> f64 {
        if self.legal_balls == 0 {
            0.0
        } else {
            f64::from(self.runs) * 6.0 / f64::from(self.legal_balls)
        }
    }
}

/// Calculate runs per over from a count of legal balls.
pub fn run_rate(runs: u32, legal_balls: u32) -> f64 {
    if legal_balls == 0 {
        0.0
    } else {
        f64::from(runs) * 6.0 / f64::from(legal_balls)
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn delivery(runs: u32, extras: Extras) -> Delivery {
        Delivery {
            batter_runs: runs,
            extras,
            dismissal: None,
            wicket: false,
            fielder_present: false,
            striker_present: true,
            non_striker_present: true,
            batters_crossed: false,
        }
    }

    #[test]
    fn calculates_run_rate_and_handles_zero_balls() {
        assert_eq!(run_rate(30, 20), 9.0);
        assert_eq!(run_rate(0, 0), 0.0);
    }

    #[test]
    fn validates_extras_combinations() {
        assert!(Extras { wides: 1, no_balls: 1, ..Extras::default() }.validate().is_err());
        assert!(Extras { byes: 1, leg_byes: 1, ..Extras::default() }.validate().is_err());
        assert_eq!(Extras { no_balls: 1, byes: 2, ..Extras::default() }.total(), 3);
    }

    #[test]
    fn aggregates_runs_and_only_legal_balls() {
        let totals = InningsTotals::default()
            .record(delivery(4, Extras::default())).unwrap()
            .record(delivery(0, Extras { wides: 1, ..Extras::default() })).unwrap()
            .record(delivery(0, Extras { no_balls: 1, byes: 2, ..Extras::default() })).unwrap();
        assert_eq!(totals.runs, 8);
        assert_eq!(totals.legal_balls, 1);
        assert_eq!(totals.overs(), "0.1");
    }

    #[test]
    fn rejects_invalid_dismissal_and_crossing_combinations() {
        let invalid = Delivery {
            dismissal: Some(DismissalKind::Bowled),
            wicket: true,
            extras: Extras { no_balls: 1, ..Extras::default() },
            ..delivery(0, Extras::default())
        };
        assert!(invalid.validate().is_err());

        let crossing = Delivery {
            batters_crossed: true,
            ..delivery(0, Extras::default())
        };
        assert!(crossing.validate().is_err());
    }

    #[test]
    fn counts_bowler_wickets_correctly() {
        assert!(DismissalKind::Bowled.counts_as_bowler_wicket());
        assert!(!DismissalKind::RunOut.counts_as_bowler_wicket());
    }

    #[test]
    fn records_generic_wicket_without_dismissal_metadata() {
        let event = Delivery {
            wicket: true,
            ..delivery(0, Extras::default())
        };
        let totals = InningsTotals::default().record(event).unwrap();
        assert_eq!(totals.wickets, 1);
    }

    #[test]
    fn enforces_ten_wicket_limit() {
        let totals = InningsTotals { wickets: 10, ..InningsTotals::default() };
        let out = Delivery {
            dismissal: Some(DismissalKind::RunOut),
            wicket: true,
            ..delivery(0, Extras::default())
        };
        assert!(totals.record(out).is_err());
    }

    #[test]
    fn matches_shared_delivery_golden_vectors() {
        let vectors = include_str!("../../tests/fixtures/golden/delivery_vectors.csv");
        for line in vectors.lines().skip(1) {
            let fields: Vec<&str> = line.split(',').collect();
            assert_eq!(fields.len(), 11, "malformed vector: {line}");
            let delivery = Delivery {
                batter_runs: fields[1].parse().unwrap(),
                extras: Extras {
                    wides: fields[2].parse().unwrap(),
                    no_balls: fields[3].parse().unwrap(),
                    byes: fields[4].parse().unwrap(),
                    leg_byes: fields[5].parse().unwrap(),
                    penalty_runs: fields[6].parse().unwrap(),
                },
                wicket: fields[7].parse().unwrap(),
                dismissal: None,
                fielder_present: false,
                striker_present: true,
                non_striker_present: true,
                batters_crossed: false,
            };
            delivery.validate().unwrap();
            assert_eq!(delivery.total_runs(), fields[8].parse::<u32>().unwrap(), "{}", fields[0]);
            assert_eq!((if delivery.is_legal() { 1 } else { 0 }), fields[9].parse::<u32>().unwrap(), "{}", fields[0]);
            assert_eq!(u8::from(delivery.wicket || delivery.dismissal.is_some()), fields[10].parse::<u8>().unwrap(), "{}", fields[0]);
        }
    }
}
