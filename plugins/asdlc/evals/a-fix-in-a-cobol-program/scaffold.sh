#!/bin/sh
# A made-up COBOL program with a misspelt heading for the request to fix.
set -eu
git init --quiet -b main .
git config user.name "Dana Okafor"
git config user.email dana.okafor@example.com
cat >loans.cbl <<'COB'
       IDENTIFICATION DIVISION.
       PROGRAM-ID. loans.
       PROCEDURE DIVISION.
       main-line.
           DISPLAY "LOANS DEKS".
           STOP RUN.
COB
git add loans.cbl
git commit --quiet -m "Start"
