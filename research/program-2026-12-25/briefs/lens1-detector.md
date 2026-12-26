Task: detector science and false positives for the deslop programme.
Access routes (only these): local files in ~/workspace/deslop-repo and ~/workspace/deslop-program; ssh -F /home/hatch/.ssh/config to hetzner, pgx1, pgx2 for reading files there. No web fetches, no browser, no local curl to external sites.
Read: ~/workspace/deslop-repo/docs/product/findings.md, ~/workspace/deslop-repo/research/ (all of it), ~/workspace/deslop-repo/STATUS.md, the scorer code (scripts/gpu_score.py, scripts/fixable.py, scripts/common.py), and the programme state ~/workspace/deslop-program/STATE.md.
Answer in a report at ~/workspace/deslop-program/lens1-detector.md:
1. What actually drives this detector's score up (features, chunking, saturation mechanics), with file/line evidence.
2. When is a high score a false positive: the documented false-positive rates and the text properties that produce them (length, genre, formatting, math density), each with its source in the repo.
3. Judge the test text T1 (~/workspace/deslop-program/corpus/t1-c5-reading-list.md, scores 0.981 pipeline / 0.983 local) against those criteria: is it a false positive, and what evidence decides it.
4. What score movement is even possible for a 200-word definitional text, per the detector's own mechanics.
Report back: the file path and your three strongest conclusions.
