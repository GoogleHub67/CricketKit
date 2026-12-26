//! Supporting Rust components for CricketKit.

/// Calculate runs per over from a count of legal balls.
pub fn run_rate(runs: u32, legal_balls: u32) -> f64 {
    if legal_balls == 0 {
        return 0.0;
    }
    f64::from(runs) * 6.0 / f64::from(legal_balls)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn calculates_run_rate() {
        assert_eq!(run_rate(30, 20), 9.0);
    }

    #[test]
    fn handles_zero_legal_balls() {
        assert_eq!(run_rate(0, 0), 0.0);
    }
}
