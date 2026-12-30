# Either Side

*A chess variant for two players*

**You can stop the rewind, but you give up the right to choose your color.**

Play a game of chess. If it ends in a draw, walk backward through the
game, asking at each real choice, **“Would you play either side from
here if the old move were off limits?”** The first objection sends you
back to the last position you both accepted. This time, someone has to
find a different move.

[Printable rules](either-side.pdf) · [Interactive example](either-side.html) · [Example for a chessboard (PGN)](example.pgn)

Download `either-side.html` and open it in a browser to try both votes,
choose a color and play a different move. It works offline.

## How to play

1. **Play ordinary chess.** Record the moves. A win ends the match. A
   draw starts a review. Keep your names separate from your colors,
   since you may change sides.
2. **Walk backward one move at a time.** Start just before the final
   move. A move means one turn by White or Black. Skip any position
   with no legal move left untried. If the only reply to check was the
   one you played, there is nothing to vote on.
3. **Vote simultaneously.** Each player privately picks **Either**
   (“I'd take either side”) or **One side** (“I'd only take one side”).
   Reveal together. No one needs to say which color they prefer.
4. **Keep the last board you both accepted.** Whenever you both say
   Either, mark that position and step back again. At the first One side
   vote, stop. Return to the marked position, one eligible step **forward**
   from the objection, toward the drawn ending.
5. **Assign colors and play a new move.** The player who says Either
   chooses White or Black. If both say One side, a fair coin assigns
   the colors. The board still determines whose turn it is. Whoever
   controls that color must start with a legal move never tried from
   this position in the match. Ordinary chess then resumes. If the new
   line draws, review it the same way.

| Your vote | Their vote | What happens |
|:--|:--|:--|
| Either | Either | Mark this board and continue backward. |
| Either | One side | You choose your color at the marked board. |
| One side | Either | They choose their color at the marked board. |
| One side | One side | Assign colors at the marked board by a fair coin toss. |

## A three-move example

Ada has White and Ben has Black. Black plays **38...Rd8**. White
takes the rook with **39.Rxd8+**. Black must play **39...Kxd8**.
Only the kings remain, so the game is drawn.

![The forced recapture, the accepted position, the objection and the new rook move](rewind.svg)

1. **Skip** the position before 39...Kxd8. Black had exactly one legal reply.
2. **Mark** the position before 39.Rxd8+. Both players say Either.
3. **Stop** one move earlier, before 38...Rd8. Ada says Either. Ben says One side.
4. **Return** to the board **after 38...Rd8**. Ada chooses Black.
   Ben now has White. He cannot repeat 39.Rxd8+, so he plays **39.Rg3**.
   Both rooks stay on the board.

Even though Ada chose the color, **Ben makes the new move**. The
objection fixed where to stop searching. It left Black's 38...Rd8
on the board.

## Why the vote is strategic

If your opponent says One side, saying Either wins you the choice
of color. If they say Either, your One side vote can stop the search,
but they get to choose. The question is whether you would rather risk
an earlier position or let your opponent choose at the last one you
both accepted.

Imagine you put your chances of winning at 60% with White and 40%
with Black on the marked board, taking the banned move into account.
If you both object, the coin gives you a 50% chance on average.

| Your decision | They say Either | They say One side |
|:--|:--|:--|
| Either | Continue the search | You choose White · 60% |
| One side | They give you Black · 40% | Random colors · 50% |

The numbers are illustrative and assume your opponent wants to minimize
your chance of winning. If continuing looks worse to you than 40%, you
might stop even though you expect to get Black. The votes are strategic
choices. They cannot certify that a position is objectively equal.

## Proposed conventions for edge cases

* **No mark yet.** If someone objects at the very first eligible position,
  use that position and assign colors by the same voting rule.
* **Nobody objects.** At the beginning of the game, use the earliest
  marked position and assign colors by lot. A new first move is still required.
* **Another draw.** Review the current move history, including the part
  kept from before the restart. Keep a separate match-wide record of all
  moves tried, even on abandoned lines. For this record, a position means
  the same piece placement, side to move, castling rights and available
  en passant captures. Restore the game state at the restart, including the halfmove
  count and the repetition history up to that point. Only the first move
  of the resumed line must be new. Play it before another draw offer or claim.
* **A guaranteed match result.** A forced change of move can still lead
  to a draw. For tournament play, agree on a replay limit in advance.
  If it is reached after a draw, or no eligible position remains, play
  one final game from the standard starting position with colors drawn
  by lot. White must win. A draw awards the match to Black. This optional
  finish guarantees a match winner even if the last game is drawn.
