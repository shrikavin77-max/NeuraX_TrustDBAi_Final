# Three minutes at the laptop

Before presenting, run start_neurax.bat, close private tabs, use sample data and choose Offline. Keep the backup folder open. Make the actual verdict visible even if it differs from rehearsal.

**0:00–0:25 · Hook**  
“An AI-generated SQL query can be perfectly valid, execute successfully, and still answer the wrong question. Imagine asking for average price and getting a rounded number you never asked for. If the AI faithfully describes the output, checking its sentence alone won't catch that mistake. We built NEURA-X to challenge the query itself.”

**0:25–0:55 · Click Grand Finale demo**  
“Who has the highest attendance? The local engine queries the college sample. Here's the answer and its verdict. Open the claim, and the returned value is visible. Scroll to the result table and SQL. We can inspect exactly what was asked of the database. Now let's see what execution alone misses.”

**0:55–1:30 · Challenge → Audit candidate**  
“This is intentionally faulty SQL. The average and column agree with the question. There's also a rounding operation. We generate isolated databases, then calculate an expected answer in Python from an independently extracted contract. Expand Synthetic inputs. On this boundary example the exact average is 6.625. The candidate gives 7. A single discrepancy is enough to challenge it. Passing a finite number of examples would still leave uncertainty.”

**1:30–2:00 · Audit and Repair**  
“Follow the highlighted change. The repair targets the extra rounding. Inspect the accepted or rejected SQL and replay checks. Each proposal must pass security and semantic checks, with an additional holdout trial. If the evidence is insufficient we preserve that outcome, including failed attempts.”

**2:00–2:30 · Receipt → Verify signature**  
“We're back to the real college query. The lab never ran against source records. Here's the recorded claim and its result reference. Expand the signed stages. They link the question, SQL, checks and decision. Save the receipt and public key separately. A valid signature authenticates the record. A false claim can also be faithfully recorded.”

**2:30–3:00 · Evaluate**  
“On our small internal benchmark, static checks flagged 36 of 38 errors. The full pipeline flagged 37, including rounding. There was one false alarm and two undecided labeled cases. Thirty-one repairs matched reference outputs. Generation and scalar attribution remain weaker. NEURA-X challenges the query, checks the evidence and gives you a receipt you can independently inspect.”

## 60-second backup

“Does a successful query answer the right question? Consider average price. Rounding it to an integer still runs. In NEURA-X, a separate intent contract drives a Python calculation over synthetic data. Here the expected average is 6.625. The candidate returns 7. We preserve that witness, remove the rounding and run the checks again. For a normal attendance query, the answer links to the returned cells and a signed record. Verify it with a trusted key. That establishes authenticity, while factual accuracy is a separate decision. On 38 deliberately faulty candidates we flagged 37 and repaired 31 to sample matches. We still saw a false alarm. Our goal is to make both the evidence and its limits visible.”

## Recovery

Switch to offline and restart the guide if a provider fails. If the server stops, restart with the batch file. For a changed key, use the saved public key in Independent offline signature check. If live execution fails, explicitly switch to recorded evidence. Show attendance, lab, repair, evidence and arena PNGs in order, then benchmark.md. Explain any actual failure. Use the saved receipt with the CLI in README.
