      *> Prices a parcel at the counter and keeps a line for each one sent.
      *> A made-up program, written as an example for asdlc.
       IDENTIFICATION DIVISION.
       PROGRAM-ID. postage.
       ENVIRONMENT DIVISION.
       INPUT-OUTPUT SECTION.
       FILE-CONTROL.
           SELECT OPTIONAL sent-file ASSIGN TO "sent.txt"
               ORGANIZATION LINE SEQUENTIAL.
       DATA DIVISION.
       FILE SECTION.
       FD  sent-file.
       01  sent-line.
           05  sent-date        PIC 9(8).
           05  sent-zone        PIC X.
           05  sent-grams       PIC 9(4).
           05  sent-price       PIC 9(3)V99.
       WORKING-STORAGE SECTION.
       01  ws-choice            PIC X.
       01  ws-grams             PIC 9(4).
       01  ws-zone              PIC X.
       01  ws-price             PIC 9(3)V99.
       01  ws-shown             PIC ZZ9.99.
       01  ws-answer            PIC X.
       01  ws-hundreds          PIC 9(3).
       01  ws-message           PIC X(40).
       PROCEDURE DIVISION.
       counter.
           PERFORM UNTIL ws-choice = "X"
               DISPLAY " " LINE 1 COL 1 ERASE EOS
               DISPLAY "PARCEL COUNTER" LINE 1 COL 30
               DISPLAY "1  Send a parcel" LINE 5 COL 10
               DISPLAY "X  Leave" LINE 6 COL 10
               DISPLAY ws-message LINE 22 COL 10
               DISPLAY "Choice [ ]" LINE 9 COL 10
               MOVE SPACE TO ws-choice
               ACCEPT ws-choice LINE 9 COL 18 UPDATE
               MOVE FUNCTION UPPER-CASE(ws-choice) TO ws-choice
               MOVE SPACES TO ws-message
               EVALUATE ws-choice
                   WHEN "1" PERFORM send-parcel
                   WHEN "X" CONTINUE
                   WHEN OTHER MOVE "Choose 1 or X" TO ws-message
               END-EVALUATE
           END-PERFORM
           STOP RUN.

       send-parcel.
           DISPLAY " " LINE 1 COL 1 ERASE EOS
           DISPLAY "SEND A PARCEL" LINE 1 COL 30
           DISPLAY "Weight in grams" LINE 5 COL 10
           DISPLAY "Zone (H home, A abroad)" LINE 6 COL 10
           MOVE 0 TO ws-grams
           ACCEPT ws-grams LINE 5 COL 40 UPDATE
           IF ws-grams = 0
               MOVE "No weight, nothing sent" TO ws-message
               EXIT PARAGRAPH
           END-IF
           MOVE SPACE TO ws-zone
           PERFORM UNTIL ws-zone = "H" OR "A"
               ACCEPT ws-zone LINE 6 COL 40 UPDATE
               MOVE FUNCTION UPPER-CASE(ws-zone) TO ws-zone
           END-PERFORM
           PERFORM price-parcel
           MOVE ws-price TO ws-shown
           DISPLAY "Price" LINE 8 COL 10
           DISPLAY ws-shown LINE 8 COL 40
           DISPLAY "Send it (Y/N) [ ]" LINE 10 COL 10
           MOVE SPACE TO ws-answer
           ACCEPT ws-answer LINE 10 COL 25 UPDATE
           IF FUNCTION UPPER-CASE(ws-answer) = "Y"
               PERFORM keep-parcel
               MOVE "Sent" TO ws-message
           ELSE
               MOVE "Not sent" TO ws-message
           END-IF.

      *> 2.50 at home and 9.75 abroad, then for each 100 grams begun
      *> after the first 500, 0.35 at home and 1.20 abroad.
       price-parcel.
           MOVE 0 TO ws-hundreds
           IF ws-grams > 500
               COMPUTE ws-hundreds = (ws-grams - 500 + 99) / 100
           END-IF
           IF ws-zone = "H"
               COMPUTE ws-price = 2.50 + 0.35 * ws-hundreds
           ELSE
               COMPUTE ws-price = 9.75 + 1.20 * ws-hundreds
           END-IF.

       keep-parcel.
           ACCEPT sent-date FROM DATE YYYYMMDD
           MOVE ws-zone TO sent-zone
           MOVE ws-grams TO sent-grams
           MOVE ws-price TO sent-price
           OPEN EXTEND sent-file
           WRITE sent-line
           CLOSE sent-file.
