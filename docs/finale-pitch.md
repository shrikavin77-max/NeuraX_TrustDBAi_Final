# HackWithAmyPo Finale · December 21, 2026

## 1 · NEURA-X 2.0
**Don't just get answers. Get proof.**  
TrustDB AI · Grand Finale Edition. Show screens/home.png. Ask the audience what a green execution check actually guarantees.

## 2 · The problem
Ask for average product price. Show `SELECT ROUND(AVG(price), 0) FROM products`. The database returns a number. Who authorized rounding?

## 3 · Three different questions
Did the SQL execute? Is the sentence supported by those rows? Did the SQL answer the intended question? A system can pass the first two and fail the third.

## 4 · Our solution
Read the question twice through separate paths. Generate SQL and extract a structured contract. Validate safety, compare semantics, challenge behavior, repair when supported, execute under restrictions, check claims and sign the record.

## 5 · A database built to disagree
Show screens/lab.png. Synthetic SQLite and an independent Python calculation see the same generated rows. Static alignment missed rounding. On the boundary fixture, expected 6.625 and observed 7 disagree. One witness refutes that candidate for the contract.

## 6 · AutoHeal SQL
Show screens/repair.png. The proposal removes ROUND and keeps AVG(price). Inspect security, repeat the audit and replay the discrepancy with additional holdout data. Accept only a supported correction. Surface abstentions.

## 7 · Evidence DNA
Show screens/evidence.png. Follow the attendance claim to a result cell. Twelve SHA-256-linked stages record the decision. Verify Ed25519 against a separately trusted public key. An authentic receipt can record an incorrect answer.

## 8 · Live demo
Start Grand Finale demo. Ask about attendance, challenge rounding, run repair, verify the attendance receipt, then open Evaluation Arena. The synthetic-only audit has no source receipt.

## 9 · What we measured
Open the live Evaluation Arena. Of 38 faulty candidates, conventional execution flagged 0, static checks flagged 36 and the full pipeline flagged 37. Full flagged 1 of 38 correct controls. Two labeled cases had no decision. 31 of 38 faulty candidates were repaired to sample matches. Full median 75.793 ms over 77 local candidates. Separate offline generation matched 5/5 strict average references. All ten scalar claims were flagged for review with zero explicit contradictions.

## 10 · Where this helps
An analyst can inspect an unexpected number before forwarding it. An auditor can check the exact record later. Next steps are independent datasets, better scalar attribution, wider SQL support, access control and managed signing identities. Finite testing leaves uncertainty.
