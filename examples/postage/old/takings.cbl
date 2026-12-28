      *> Adds up the parcels sent and prints the takings of each zone.
      *> A made-up program, written as an example for asdlc.
       IDENTIFICATION DIVISION.
       PROGRAM-ID. takings.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT OPTIONAL sent-file ASSIGN TO "sent.txt"
               ORGANIZATION LINE SEQUENTIAL.
           SELECT report-file ASSIGN TO "takings.txt"
               ORGANIZATION LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  sent-file.
       01  sent-line.
           05  FILLER           PIC 9(8).
           05  sent-zone        PIC X.
           05  FILLER           PIC 9(4).
           05  sent-price       PIC 9(3)V99.
       FD  report-file.
       01  report-line          PIC X(40).
       WORKING-STORAGE SECTION.
       01  ws-ended             PIC X VALUE "N".
       01  ws-home              PIC 9(3)V99 VALUE 0.
       01  ws-abroad            PIC 9(3)V99 VALUE 0.
       01  ws-count             PIC 9(4) VALUE 0.
       01  ws-row.
           05  ws-label         PIC X(10).
           05  ws-amount        PIC ZZ9.99.
       PROCEDURE DIVISION.
       main-line.
           OPEN INPUT sent-file
           PERFORM UNTIL ws-ended = "Y"
               READ sent-file
                   AT END MOVE "Y" TO ws-ended
                   NOT AT END PERFORM add-parcel
               END-READ
           END-PERFORM
           CLOSE sent-file
           OPEN OUTPUT report-file
           MOVE "Home" TO ws-label
           MOVE ws-home TO ws-amount
           WRITE report-line FROM ws-row
           MOVE "Abroad" TO ws-label
           MOVE ws-abroad TO ws-amount
           WRITE report-line FROM ws-row
           CLOSE report-file
           CALL "SYSTEM" USING "lpr takings.txt"
           DISPLAY "PARCELS " ws-count
           IF ws-count = 0
               MOVE 4 TO RETURN-CODE
           END-IF
           STOP RUN.

      *> A total has room for 999.99, and what is above it is lost.
       add-parcel.
           ADD 1 TO ws-count
           IF sent-zone = "H"
               COMPUTE ws-home = ws-home + sent-price
           ELSE
               COMPUTE ws-abroad = ws-abroad + sent-price
           END-IF.
