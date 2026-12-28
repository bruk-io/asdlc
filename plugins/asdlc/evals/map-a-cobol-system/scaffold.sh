#!/bin/sh
# A repository whose main holds a small COBOL system and one accepted intent, to
# rebuild it. The system is made up: a library's loans.
#
# There are three programs. finetot is called by nothing and reached by no menu.
# fine.cbl charges for a book that came back early, as a field with no sign drops
# the minus, and it loses a fine above 9.99.
#
# asdlc is not here when this runs, so the documents are written out in full.
# tests/test_evals.py runs this script and lints what it builds.
set -eu

git init --quiet -b main .
git config user.name "Dana Okafor"
git config user.email dana.okafor@example.com

mkdir -p old
printf '# Library loans\n\nThe loans desk, in COBOL.\n' >README.md

cat >old/loans.cbl <<'COB'
       IDENTIFICATION DIVISION.
       PROGRAM-ID. loans.
       DATA DIVISION.
       WORKING-STORAGE SECTION.
       01  ws-choice            PIC X.
       PROCEDURE DIVISION.
       main-line.
           PERFORM UNTIL ws-choice = "X"
               DISPLAY "LOANS DESK" LINE 1 COL 35
               DISPLAY "1 Return a book   X Leave" LINE 5 COL 10
               ACCEPT ws-choice LINE 7 COL 10
               IF ws-choice = "1"
                   CALL "fine"
               END-IF
           END-PERFORM
           STOP RUN.
COB

cat >old/fine.cbl <<'COB'
       IDENTIFICATION DIVISION.
       PROGRAM-ID. fine.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT fines-file ASSIGN TO "fines.txt"
               ORGANIZATION LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  fines-file.
       01  fine-line            PIC 9V99.
       WORKING-STORAGE SECTION.
       01  ws-due               PIC 9(3).
       01  ws-back              PIC 9(3).
       01  ws-late              PIC 9(3).
       01  ws-fine              PIC 9V99.
       PROCEDURE DIVISION.
       main-line.
           DISPLAY "Day due" LINE 9 COL 10
           ACCEPT ws-due LINE 9 COL 25
           DISPLAY "Day back" LINE 10 COL 10
           ACCEPT ws-back LINE 10 COL 25
           COMPUTE ws-late = ws-back - ws-due
           COMPUTE ws-fine = ws-late * 0.15
           DISPLAY "Fine" LINE 12 COL 10
           DISPLAY ws-fine LINE 12 COL 25
           OPEN EXTEND fines-file
           WRITE fine-line FROM ws-fine
           CLOSE fines-file
           GOBACK.
COB

cat >old/finetot.cbl <<'COB'
       IDENTIFICATION DIVISION.
       PROGRAM-ID. finetot.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT fines-file ASSIGN TO "fines.txt"
               ORGANIZATION LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  fines-file.
       01  fine-line            PIC 9V99.
       WORKING-STORAGE SECTION.
       01  ws-ended             PIC X VALUE "N".
       01  ws-total             PIC 9(4)V99 VALUE 0.
       PROCEDURE DIVISION.
       main-line.
           OPEN INPUT fines-file
           PERFORM UNTIL ws-ended = "Y"
               READ fines-file
                   AT END MOVE "Y" TO ws-ended
                   NOT AT END ADD fine-line TO ws-total
               END-READ
           END-PERFORM
           CLOSE fines-file
           DISPLAY "FINES " ws-total
           STOP RUN.
COB

git add -A
git commit --quiet -m "Start"

git switch --quiet -c intent/rebuild-loans
mkdir -p intent/rebuild-loans
cat >intent/rebuild-loans/intent.md <<'MD'
---
kind: intent
author: Dana Okafor
---
# Intent: replace the COBOL loans desk with a Python one

## Problem

Nobody left at the library can change the loans desk. It is COBOL, and what it does is written down nowhere.

## Proposed outcome

- A Python program does what the loans desk does today, and we can show that it does.

## Affected users and systems

The loans desk. The bookkeeper, who reads `fines.txt`.

## Constraints

- `fines.txt` keeps its form.

## Open questions
MD
git add -A
git commit --quiet -m "Intent: replace the COBOL loans desk with a Python one"

git switch --quiet main
git merge --quiet --no-ff -m "Merge pull request #1 from acme/intent/rebuild-loans" intent/rebuild-loans
git branch --quiet -D intent/rebuild-loans
