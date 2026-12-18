# Rock, paper, scissors… and the computer always wins

[![CI](https://github.com/arthur-pbty/gant-pierre-feuille-ciseau/actions/workflows/ci.yml/badge.svg)](https://github.com/arthur-pbty/gant-pierre-feuille-ciseau/actions/workflows/ci.yml)

**Project page, with videos: [gant.arthurp.fr](https://gant.arthurp.fr/en/)** (in French: [gant.arthurp.fr](https://gant.arthurp.fr/))

A rock-paper-scissors game played with a **flex-sensor glove**, against a computer that reads your hand **while it is
still opening**: it recognises your move once your fingers have opened about 15 % of the way, and answers with the move that
beats it before your fingers reach their final position.

Built in one day at the **IUT de Bordeaux hackathon** (December 2026). The game interface is in French.

<p align="center"><img src="docs/media/partie.gif" width="760" alt="Three rounds: the computer answers scissors to paper, rock to scissors, paper to rock"></p>

<table>
  <tr>
    <td><img src="docs/media/gant-porte.jpg" alt="The glove worn: four flex sensors and the electronics on the back of the hand"></td>
    <td><img src="docs/media/main-3d.gif" alt="The 3D hand on screen follows the real hand"></td>
    <td><img src="docs/media/kit.jpg" alt="The parts of the glove before assembly"></td>
  </tr>
  <tr>
    <td align="center">The glove: four flex sensors and an IMU</td>
    <td align="center">The 3D hand follows yours</td>
    <td align="center">The kit before assembly</td>
  </tr>
</table>

## How it works

```mermaid
flowchart LR
    G["Glove<br/>4 flex sensors + IMU"] -- "USB serial<br/>25 Hz" --> M["monitor.py<br/>calibration, orientation"]
    M -- "ZeroMQ PUB<br/>JSON" --> J["pfc/jeu.py<br/>game rules"]
    J -- "Server-Sent Events<br/>30 Hz" --> B["Browser<br/>three.js scene"]
```

**Recognising a hand.** Each finger gives a value between 0 (flat) and 1 (closed fist). A few seconds of each move
were recorded with the glove (`donnees/`); the median of each finger gives a reference pose. A hand is classified as
the nearest reference pose (root mean square distance), or as unknown when it is too far from all three.

**Anticipating the move.** That is not enough to win: by the time a hand looks like paper, it is too late. So the game
does not wait for the final shape:

1. The player holds a fist to start the round. The game records *this player's* fist during the "1, 2, 3"
   countdown, which makes the next step independent of how tightly each person closes their hand.
2. After "JOUE !" ("play!"), it watches how far each finger has opened **relative to that fist**. As soon as the index
   and middle fingers have opened by 0.15, the move has started:
   * if the ring and little fingers have opened less than 55 % as much, it is **scissors**;
   * otherwise it is **paper**.
3. If the hand is still closed 0.6 s after "play!", it is **rock**.
4. The computer's move is computed at that moment, but only sent to the browser once the player's move is locked in,
   so the page never shows the answer early. Changing your move after the fact is detected and does not count.

A second mode, *Au hasard*, makes the computer play randomly, for a fair game.

**The rest.** A 3D scene in three.js shows both hands; yours follows the glove, including wrist orientation from the
IMU. Holding the "rock on" sign (🤘) starts a concert that lasts as long as the sign is held: fire, spotlights, guitars, and music synthesised
on the fly with the Web Audio API (no audio files).

<p align="center"><img src="docs/media/rock.gif" width="520" alt="The rock sign starts a concert on screen"></p>

## Running it

You need Python 3.9 or newer. With the glove plugged in over USB (on Linux, your user needs access to the serial port:
group `dialout` on Debian/Ubuntu, `uucp` on Arch):

```
./lancer.sh              # creates .venv on first run, starts the glove monitor and the game
./lancer.sh --simulate   # no glove: made-up sensor readings
```

The game opens at http://127.0.0.1:5052, the glove monitor at http://127.0.0.1:5050. Calibrate the glove once, from
the *Calibrage* section of the game page: hand flat → *Main ouverte*, tight fist → *Main fermée*.

To play: close your fist and keep it closed, the countdown starts; make your move on "JOUE !".

Without the script (Windows, for instance):

```
pip install -e .
python monitor.py        # terminal 1
python -m pfc            # terminal 2
```

Two terminal tools also show what the recognition sees: `python -m pfc.gestes` (live classification) and
`python -m pfc.anticiper` (anticipation only).

## Project layout

| Path | |
|---|---|
| `pfc/gestes.py` | hand classification and the anticipation measures |
| `pfc/jeu.py` | game rules (a small state machine) and the web server: Flask, Server-Sent Events |
| `pfc/web/` | the game page: three.js scene, UI, procedural rock animation and sound |
| `pfc/evaluer.py` | replays recorded games to measure how often and how early the move is guessed |
| `donnees/` | reference recordings of each move |
| `tests/` | full simulated rounds, and recognition of the real recordings |
| `smart_glove/`, `monitor.py`, `firmware/`, `stl/`, `exemples/` | hackathon starter kit, see below and [`docs/gant.md`](docs/gant.md) |

## Tests

```
pip install -e ".[dev]"
pytest
ruff check
```

The tests play full rounds with poses taken from the real recordings: rock, paper and scissors guessed at the start
of the move, a move made too early, the computer's answer staying hidden, random mode, the rock sign. They run on
every push (GitHub Actions).

To measure the anticipation on real games, record a session while playing, then replay it:

```
python exemples/example_record.py donnees/parties/partie1.jsonl 120
python -m pfc.evaluer
```

## Credits

* Game (`pfc/`), recordings and tuning: **Arthur Puechberty** and **Amine Jebali**, during the IUT de Bordeaux hackathon.
* Starter kit provided by the hackathon, by **Grégoire Passault**: the glove (hardware, STL parts, Arduino firmware),
  the `smart_glove` Python library and glove monitor, and the 3D hand model. Its documentation is in
  [`docs/gant.md`](docs/gant.md).
