# Three minutes at the laptop

Before presenting, run start_neurax.bat, close private tabs, use sample data and choose Offline. Keep the backup folder open. Make the actual verdict visible even if it differs from rehearsal.

**0:00–0:25 · Hook**  
“An AI-generated SQL query can be perfectly valid, execute successfully, and still answer the wrong question. Imagine asking for average price and getting a rounded number you never asked for. If the AI faithfully describes the output, checking its sentence alone won't catch that mistake. We built NEURA-X to challenge the query itself.”

**0:25–0:55 · Click Grand Finale demo**  
“Who has the highest attendance? The local engine queries the college sample. Here's the answer and its verdict. Open the claim, and the returned value is visible. Scroll to the result table and SQL. We can inspect exactly what was asked of the database. Now let's see what execution alone misses.”

**0:55–1:30 · Challenge**

“Current Query shows the same attendance question, SQL and College database. These are the synthetic checks from Ask. We can recheck the SQL in isolation. Here the supported checks found no error.”

**1:30–2:00 · Repair**

“AutoHeal says no repair is required. It keeps the original candidate and shows what was checked.”

**2:00–2:30 · Receipt**

“Verify the attendance signature. The signed record contains the question, SQL, checks and result. The recheck has its own evidence. The signature authenticates the record. A finite set of tests has limits.”

**Optional e-commerce example**

Choose Challenge → Demo Scenarios → Precision loss after AVG. Audit the candidate, then choose Repair → Audit and Repair. Show the independent mean of 6.625 and observed 7. Verify the synthetic receipt. Switch to Current Query to resume the attendance answer.

**2:30–3:00 · Evaluate**  
“On our small internal benchmark, static checks flagged 36 of 38 errors. The full pipeline flagged 37, including rounding. There was one false alarm and two undecided labeled cases. Thirty-one repairs matched reference outputs. Generation and scalar attribution remain weaker. NEURA-X challenges the query, checks the evidence and gives you a receipt you can independently inspect.”

## 60-second backup

“Does a successful query answer the right question? Consider average price. Rounding it to an integer still runs. In NEURA-X, a separate intent contract drives a Python calculation over synthetic data. Here the expected average is 6.625. The candidate returns 7. We preserve that witness, remove the rounding and run the checks again. For a normal attendance query, the answer links to the returned cells and a signed record. Verify it with a trusted key. That establishes authenticity, while factual accuracy is a separate decision. On 38 deliberately faulty candidates we flagged 37 and repaired 31 to sample matches. We still saw a false alarm. Our goal is to make both the evidence and its limits visible.”

## Recovery

Switch to offline and restart the guide if a provider fails. If the server stops, restart with the batch file. For a changed key, use the saved public key in Independent offline signature check. If live execution fails, explicitly switch to recorded evidence. Show attendance, lab, repair, evidence and arena PNGs in order, then benchmark.md. Explain any actual failure. Use the saved receipt with the CLI in README.
