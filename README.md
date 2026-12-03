# Merge Sort: Scholarship Shortlist

A Gradio app that ranks scholarship applicants with a hand-written Merge Sort and animates every step of the sort.

## Chosen Problem

A scholarship committee has a list of applicants, each with a name, GPA, volunteer hours and essay score. The app turns those into one final score per applicant, ranks everyone from highest to lowest, and shows the top N as the shortlist.

**Final score (out of 100)** = (GPA ÷ 4.3 × 50) + (essay ÷ 10 × 30) + (volunteer hours ÷ 100 × 20)

- GPA is worth the most (50 points) because it covers the most work over the longest time.
- The essay is worth 30 points and volunteering 20.
- Volunteer hours stop counting at 100, so nobody can make the shortlist on hours alone.

## Chosen Algorithm: Merge Sort

**Why it fits this problem**

- **It is stable.** If two applicants end up with the same final score, Merge Sort keeps them in the order they were entered. For a scholarship that matters: the rule for ties should be predictable, not a side effect of how the sort happened to move things around. In the sample data Liam T. and Sofia K. both score 75.00, and Liam stays ahead because he was entered first.
- **It is always O(n log n).** The exact number of comparisons changes a little with the starting order (8 applicants take 12 comparisons if they start sorted and up to 17 if they start scrambled; the sample data takes 14), but the growth is O(n log n) in every case. Quick Sort with a simple first-element or last-element pivot slows down to O(n²) on a list that is already sorted, which is common when applicants are entered roughly in order.
- **It is easy to show.** Each merge is "compare the front of two groups, move the higher one", which a non-expert can follow.

**Preconditions.** Merge Sort does not need the data to be in any order first. It only needs every applicant to have a score that can be compared, so the app checks the table before sorting: every row needs a name, a GPA from 0 to 4.3, volunteer hours of 0 or more, and an essay score from 0 to 10. If anything is wrong, the sort does not run and the app lists what to fix and on which row.

**Assumptions.** The list is small (up to 20 applicants) so the animation stays readable. Applicants are stored as a Python list of dictionaries. Final scores are rounded to 2 decimal places before sorting, so two applicants whose scores differ by less than 0.005 count as tied and keep their entry order.

**No built-in sorting.** The sort is written by hand in `merge_sort` and `merge` in `app.py`. It uses only `while` loops, indexes and slices: no `sorted()`, no `.sort()` and no `in`. Outside the sort, `in` appears only as part of ordinary `for ... in` loops, never as a membership test. `sorted()` was used only to check the answers during testing, never in the app.

**What the user sees during the simulation.** One bar per applicant. The bar's length is the final score.

| Highlight | Meaning |
| :--- | :--- |
| Blue bar | In the left group, waiting to be merged |
| Orange bar | In the right group, waiting to be merged |
| Green bar | Already merged, in the right order for this group |
| Grey bar | Not part of the group being worked on right now |
| Dark outline + "comparing" | The two applicants being compared in this step |
| Dark outline + "just placed" | The applicant that just moved into position |
| Gold bar + "★ shortlisted" | Finished, and in the top N |

A sentence above the bars explains each step in plain English, for example "Compare Liam T. (75.00) with Sofia K. (75.00)."

## Demo

In the middle of a merge. Liam T. and Sofia K. are tied on 75.00, and Liam has just been placed ahead because he was entered first:

![A tie being settled](screenshots/1-tie-step.jpg)

Finished, with the top 3 shortlisted:

![Sorted](screenshots/2-sorted.jpg)

The result explained, with the shortlist and the full ranking:

![Results](screenshots/3-results.jpg)

## Problem Breakdown & Computational Thinking

**Decomposition**

1. Read the applicant table.
2. Check every row and report mistakes.
3. Work out a final score for each applicant.
4. Split the list in half until every group has one applicant.
5. Merge the groups back together in order, two at a time.
6. Record a snapshot at every split, compare and placement.
7. Play the snapshots back as an animation.
8. Show the top N, the full ranking and an explanation.

**Pattern Recognition**

- The same split happens at every level: cut the group in half, then do the same thing to each half (recursion).
- The same merge happens for every pair of groups: compare the first applicant in each group, move the higher score into the next position, repeat.
- When one group runs out, whoever is left in the other group is copied across in order.

**Abstraction**

- *Shown:* names, final scores (as bar length and as a number), which group each applicant is in, which two are being compared, who was just placed, and a plain-English sentence for the step.
- *Hidden:* the index variables (`i`, `j`, `k`, `lo`, `mid`, `hi`), the temporary copies of each half, the recursion call stack, and the GPA, hours and essay numbers during the animation (they come back in the results tables).

**Algorithm Design (input → processing → output)**

- *Input:* an editable table of applicants (text for the name, numbers for the rest), a Top N slider, and a speed slider. Sample data loads from `data/sample_applicants.csv`, and a button generates random applicants.
- *Processing:* validate → score → Merge Sort, saving a snapshot of each step.
- *Output:* the animated bars, a replay slider to look at any step again, a written result, the shortlist table and the full ranking table.

**Data types:** each applicant is a dictionary (`name` is a string; `gpa`, `hours`, `essay` and `score` are floats). The applicants are kept in a list, and the animation is a list of step dictionaries.

**Flowchart**

```mermaid
flowchart TD
    A([Start]) --> B[/User edits the applicant table,<br/>picks Top N and speed/]
    B --> C[Click Sort and animate]
    C --> D{Is every row valid?}
    D -- No --> E[/Show which rows to fix/]
    E --> B
    D -- Yes --> F[Work out each final score]
    F --> G{Group has more<br/>than 1 applicant?}
    G -- Yes --> H[Split the group in half]
    H --> G
    G -- No --> I[Compare the first applicant<br/>in the left and right groups]
    I --> J[Move the higher score<br/>into the next position]
    J --> K{Both groups still<br/>have applicants?}
    K -- Yes --> I
    K -- No --> L[Copy across whoever is left]
    L --> M{All groups merged?}
    M -- No --> I
    M -- Yes --> N[/Play the animation, then show<br/>Top N, full ranking and explanation/]
    N --> O([End])
```

## Steps to Run

You need Python 3.10 or newer.

```bash
git clone <your-repo-url>
cd <your-repo-folder>
pip install -r requirements.txt
python app.py
```

Then open http://localhost:7860 in a browser.

`requirements.txt` only contains `gradio`. The sample applicants are in `data/sample_applicants.csv`; random applicants are generated in the app.

## Live App Link (Render)

**Link:** [https://projectcisc121finnkonkin.onrender.com/?](https://projectcisc121finnkonkin.onrender.com/)

## Testing

**Run through the app's page**

| What I tried | Expected | Actual | Result |
| :--- | :--- | :--- | :---: |
| Sample data (8 applicants), Top N = 3 | Ranked high to low; shortlist is Noah B., Maya R., Liam T. | Noah B. 79.56, Maya R. 77.35, Liam T. 75.00, then Sofia K., Ethan P., Zoe L., Ava M., Owen D. (46 steps, 14 comparisons) | Pass |
| Two applicants tied on 75.00 (Liam T., Sofia K.) | Liam stays ahead because he was entered first | Liam T. rank 3, Sofia K. rank 4 | Pass |
| Typed `abc` as a GPA | Sort does not run; message names the row and the problem | "Row 1: GPA must be a number (got 'abc')." | Pass |

![Error message](screenshots/4-error-message.jpg)

**Edge cases and correctness checks**

These cases were run on the app's own code: the same input checking, scoring and Merge Sort functions that the buttons call. Each result was compared with the expected answer, and all 31 checks passed. For the random lists, the order was compared with Python's built-in `sorted()`. `sorted()` was only used for this checking, never in the app. In the sorting cases the applicants are named A0, A1, A2... in the order they were entered.

*Sorting*

| What I tried | Expected | Actual | Result |
| :--- | :--- | :--- | :---: |
| Empty list | Empty list back, no crash | `[]` | Pass |
| One applicant (71.5) | A0 | A0 | Pass |
| Scores 40, 90 | A1, A0 | A1, A0 | Pass |
| Scores 62.5, 88.1, 45.0, 91.3, 70.2, 55.5, 79.9 | A3, A1, A6, A4, A0, A5, A2 | A3, A1, A6, A4, A0, A5, A2 | Pass |
| Already sorted: 95, 90, 85, 80, 75 | A0, A1, A2, A3, A4 (unchanged) | A0, A1, A2, A3, A4 | Pass |
| Reverse sorted: 10, 20, 30, 40, 50, 60 | A5, A4, A3, A2, A1, A0 | A5, A4, A3, A2, A1, A0 | Pass |
| Everyone scores 75 | A0, A1, A2, A3 (entry order kept) | A0, A1, A2, A3 | Pass |
| Scores 60, 80, 90, 80, 70 (two 80s) | A2, A1, A3, A4, A0 (A1 stays ahead of A3) | A2, A1, A3, A4, A0 | Pass |
| A random list of every length from 0 to 20 | Same order as `sorted()` | Same order for all 21 lists | Pass |
| 300 random lists with scores from 0 to 15 (lots of ties) | Same order as `sorted()` | Same order for all 300 lists | Pass |
| The original list after sorting 1, 3, 2 | Still 1, 3, 2 (the app sorts a copy) | 1, 3, 2 | Pass |
| Every animation step for 8 applicants | The same 8 people in every step | The same 8 people in every step | Pass |
| The sample file, read, checked, scored and sorted | Noah B., Maya R., Liam T., Sofia K., Ethan P., Zoe L., Ava M., Owen D. | Same order, in 46 steps and 14 comparisons | Pass |

*Final score*

| What I tried | Expected | Actual | Result |
| :--- | :--- | :--- | :---: |
| Perfect applicant (GPA 4.3, 100 h, essay 10) | 100.0 | 100.0 | Pass |
| All zeros | 0.0 | 0.0 | Pass |
| GPA 3.44, 55 h, essay 8 (40 + 11 + 24 by hand) | 75.0 | 75.0 | Pass |
| 100 hours vs 500 hours, same GPA and essay | Same score, because hours are capped | Both 69.88 | Pass |

*Input checking*

| What I tried | Expected | Actual | Result |
| :--- | :--- | :--- | :---: |
| GPA typed as `abc` | Error naming the row and the field | "Row 1: GPA must be a number (got 'abc')." | Pass |
| GPA of 5.0 | Error with the allowed range | "Row 1: GPA must be between 0 and 4.3 (got 5.0)." | Pass |
| GPA of 9 on the third row | Error that names row 3 | "Row 3: GPA must be between 0 and 4.3 (got 9)." | Pass |
| Volunteer hours of -5 | Error | "Row 1: Volunteer hours cannot be negative (got -5)." | Pass |
| Essay score of 11 | Error with the allowed range | "Row 1: Essay score must be between 0 and 10 (got 11)." | Pass |
| Name left blank | Error | "Row 1: the name is missing." | Pass |
| Volunteer hours left blank | Error | "Row 1: Volunteer hours is missing." | Pass |
| One row with four mistakes | All four reported at once | 4 error messages | Pass |
| Blank rows in the table | Skipped, no error | 1 applicant read, 0 errors | Pass |
| Numbers typed as text (`"4.3"`) | Accepted | 2 applicants read, 0 errors | Pass |
| Empty table | Error asking for an applicant | "The table is empty. Add at least one applicant, or click 'Load sample applicants'." | Pass |
| 21 applicants | Error asking for 20 or fewer | "There are 21 applicants. Please keep it to 20 or fewer so the animation stays readable." | Pass |

*Result text*

| What I tried | Expected | Actual | Result |
| :--- | :--- | :--- | :---: |
| One applicant, Top N = 3 | Singular wording, and a note that everyone is shown | "Ranked 1 applicant using 0 comparisons" and "there is only 1 applicant" | Pass |
| Three applicants, Top N = 2 | 2 rows in the shortlist, 3 in the full ranking | 2 rows and 3 rows | Pass |

## Author & AI Acknowledgment

**Author:** Finn Konkin, CISC 121, Queen's University

**Sources**

- Gradio documentation: https://www.gradio.app/docs
- CISC 121 project guidelines and the Render deployment announcement

**AI acknowledgment:** This project was built with AI assistance (Level 4, allowed for the project). I used Claude through Claude Code. I chose the problem (Scholarship Shortlist), the algorithm (Merge Sort) and the scoring formula. I did the problem breakdown (decomposition, pattern recognition, abstraction and the flowchart) on my own first, then went over it with Claude to fill in the details. I wrote a working version of the Merge Sort, then went back and forth with Claude reviewing the code, and Claude helped build the Gradio interface and animation. I tested the app on a range of edge cases and checked the results were correct. Finally, Claude helped me organize and format the code and write up the README. I understand and can explain every part of the code.
