# Do draws hide the size of a great chess player's edge?

Suppose a player wins eight games, draws 30 and loses two. They won **80% of
decisive games** but scored **57.5% of the available points**. Which number
should a rating capture?

[FIDE's standard rating system](https://handbook.fide.com/chapter/B022024)
predicts points. A win earns one, a draw earns half and a loss earns zero.
Two questions follow from that distinction.

1. **How much do draws narrow the gap?** Compare a player's point share with
   their win rate in decisive games against the same field.
2. **Does Elo underrate the player?** Check whether they consistently score
   more points than their pre-event ratings predict against comparable opponents.

If `d` is the draw rate and `q` is the fraction of decisive games won, then

```text
point share = 0.5 + (1 - d) × (q - 0.5)
```

In the example, only one game in four is decisive, so the advantage shrinks
from 30 to 7.5 percentage points above 50%. If every game is
drawn, the score is 50% and the decisive win rate is undefined.

This effect holds regardless of whether perfect chess is a draw. Removing
draws changes the question and cannot establish a player's “true” Elo.
