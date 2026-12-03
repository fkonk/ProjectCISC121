"""
Scholarship Shortlist - a Merge Sort visualizer.

The user enters scholarship applicants (name, GPA, volunteer hours, essay
score). The app gives each one a final score, ranks them with a hand-written
Merge Sort, animates every step of the sort, and shows the top N shortlist.

CISC 121 project, Queen's University.
"""

import csv
import html
import os
import random
import time

import gradio as gr

# ---------------------------------------------------------------------------
# Settings
# ---------------------------------------------------------------------------

MAX_GPA = 4.3          # Queen's GPA scale goes up to 4.3
MAX_ESSAY = 10         # essays are marked out of 10
HOURS_CAP = 100        # volunteer hours past 100 earn no extra points
MAX_APPLICANTS = 20    # keeps the animation short enough to follow

# How many points (out of 100) each part of the application is worth.
GPA_POINTS = 50
ESSAY_POINTS = 30
HOURS_POINTS = 20

TABLE_HEADERS = ["Name", "GPA (0-4.3)", "Volunteer hours", "Essay score (0-10)"]
SAMPLE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                           "data", "sample_applicants.csv")

# Colours used in the animation (also explained in the legend).
BLUE = "#4C8BF5"     # left group, waiting to be merged
ORANGE = "#F5A04C"   # right group, waiting to be merged
GREEN = "#3FA66B"    # already merged, in the right order for this group
GREY = "#C3C8D0"     # not part of the group being worked on
GOLD = "#E0A800"     # made the shortlist


# ---------------------------------------------------------------------------
# Step 1: the final score
# ---------------------------------------------------------------------------

def final_score(gpa, hours, essay):
    """Turn one applicant's three numbers into a single score out of 100.

    GPA is worth 50 points, the essay 30 and volunteering 20. Volunteer hours
    stop counting at 100 so nobody can win on hours alone.
    """
    counted_hours = hours
    if counted_hours > HOURS_CAP:
        counted_hours = HOURS_CAP

    gpa_part = gpa / MAX_GPA * GPA_POINTS
    essay_part = essay / MAX_ESSAY * ESSAY_POINTS
    hours_part = counted_hours / HOURS_CAP * HOURS_POINTS
    return round(gpa_part + essay_part + hours_part, 2)


# ---------------------------------------------------------------------------
# Step 2: checking what the user typed
# ---------------------------------------------------------------------------

def is_blank(cell):
    """True if a table cell is empty (None, empty text, or NaN)."""
    if cell is None:
        return True
    if cell != cell:  # NaN is the only value that is not equal to itself
        return True
    return str(cell).strip() == ""


def read_number(cell, label, low, high, row_number, errors):
    """Convert one cell to a number and check that it is in range.

    Returns the number, or None if there was a problem (the problem is added
    to the errors list as a message the user can act on).
    """
    if is_blank(cell):
        errors.append(f"Row {row_number}: {label} is missing.")
        return None
    try:
        number = float(cell)
    except (TypeError, ValueError):
        errors.append(f"Row {row_number}: {label} must be a number (got '{cell}').")
        return None
    if number != number or number == float("inf") or number == float("-inf"):
        errors.append(f"Row {row_number}: {label} must be a normal number.")
        return None
    if number < low or (high is not None and number > high):
        if high is None:
            errors.append(f"Row {row_number}: {label} cannot be negative (got {cell}).")
        else:
            errors.append(f"Row {row_number}: {label} must be between {low} and "
                          f"{high} (got {cell}).")
        return None
    return number


def parse_applicants(rows):
    """Turn the table rows into a list of applicant dictionaries.

    Returns (applicants, errors). If errors is not empty, the sort should not
    run and the messages should be shown to the user instead.
    """
    applicants = []
    errors = []

    if rows is None:
        rows = []

    row_number = 0
    for row in rows:
        row_number += 1
        cells = list(row) + [None, None, None, None]  # pad short rows
        name, gpa, hours, essay = cells[0], cells[1], cells[2], cells[3]

        # Completely empty rows are just skipped.
        if is_blank(name) and is_blank(gpa) and is_blank(hours) and is_blank(essay):
            continue

        if is_blank(name):
            errors.append(f"Row {row_number}: the name is missing.")
        gpa = read_number(gpa, "GPA", 0, MAX_GPA, row_number, errors)
        hours = read_number(hours, "Volunteer hours", 0, None, row_number, errors)
        essay = read_number(essay, "Essay score", 0, MAX_ESSAY, row_number, errors)

        if not is_blank(name) and gpa is not None and hours is not None \
                and essay is not None:
            applicants.append({
                "name": str(name).strip(),
                "gpa": gpa,
                "hours": hours,
                "essay": essay,
                "score": final_score(gpa, hours, essay),
            })

    if len(errors) == 0 and len(applicants) == 0:
        errors.append("The table is empty. Add at least one applicant, or click "
                      "'Load sample applicants'.")
    if len(applicants) > MAX_APPLICANTS:
        errors.append(f"There are {len(applicants)} applicants. Please keep it to "
                      f"{MAX_APPLICANTS} or fewer so the animation stays readable.")
    return applicants, errors


# ---------------------------------------------------------------------------
# Step 3: Merge Sort (written by hand - no sorted(), no .sort(), no "in").
# Everything in this section uses while loops and indexes only.
# ---------------------------------------------------------------------------

def record_step(steps, kind, order, lo, hi, merged_end, left_end,
                compare, placed, message):
    """Save a snapshot of the list so the animation can replay it later."""
    steps.append({
        "kind": kind,              # "split", "compare", "place" or "done"
        "order": order,            # everyone, in their order at this moment
        "lo": lo,                  # the group being worked on is order[lo:hi]
        "hi": hi,
        "merged_end": merged_end,  # order[lo:merged_end] is already merged
        "left_end": left_end,      # order[merged_end:left_end] is the left group
        "compare": compare,        # positions of the two being compared
        "placed": placed,          # position of the one that was just placed
        "message": message,        # plain-English explanation of the step
    })


def merge(items, lo, mid, hi, steps):
    """Merge two sorted groups, items[lo:mid] and items[mid:hi], into one.

    Both groups are already sorted from highest score to lowest. We keep
    looking at the first person in each group and move the higher one into
    the next free position.
    """
    left = items[lo:mid]     # copy of the left group
    right = items[mid:hi]    # copy of the right group
    i = 0                    # next person to take from the left group
    j = 0                    # next person to take from the right group
    k = lo                   # next position to fill in the real list

    while i < len(left) and j < len(right):
        # What the list looks like right now: merged people first, then
        # whoever is still waiting in the left group, then the right group.
        order = items[:k] + left[i:] + right[j:] + items[hi:]
        left_end = k + (len(left) - i)
        record_step(steps, "compare", order, lo, hi, k, left_end, (k, left_end), None,
                    f"Compare {left[i]['name']} ({left[i]['score']:.2f}) with "
                    f"{right[j]['name']} ({right[j]['score']:.2f}).")

        # ">=" (not ">") is what makes this sort stable: on a tie the person
        # from the left group, who was listed first, stays ahead.
        if left[i]["score"] >= right[j]["score"]:
            if left[i]["score"] == right[j]["score"]:
                reason = (f"It is a tie, so {left[i]['name']} stays ahead because "
                          f"they were listed first")
            else:
                reason = f"{left[i]['name']} has the higher score"
            items[k] = left[i]
            i += 1
        else:
            reason = f"{right[j]['name']} has the higher score"
            items[k] = right[j]
            j += 1

        order = items[:k + 1] + left[i:] + right[j:] + items[hi:]
        record_step(steps, "place", order, lo, hi, k + 1, k + 1 + (len(left) - i),
                    None, k, f"{reason} and takes position {k + 1}.")
        k += 1

    # One group has run out. Whoever is left in the other group is already in
    # order, so they are copied across one at a time.
    while i < len(left):
        items[k] = left[i]
        i += 1
        order = items[:k + 1] + left[i:] + right[j:] + items[hi:]
        record_step(steps, "place", order, lo, hi, k + 1, k + 1 + (len(left) - i),
                    None, k, f"The other group is empty, so {items[k]['name']} "
                             f"takes position {k + 1}.")
        k += 1

    while j < len(right):
        items[k] = right[j]
        j += 1
        order = items[:k + 1] + left[i:] + right[j:] + items[hi:]
        record_step(steps, "place", order, lo, hi, k + 1, k + 1,
                    None, k, f"The other group is empty, so {items[k]['name']} "
                             f"takes position {k + 1}.")
        k += 1


def merge_sort(items, lo, hi, steps):
    """Sort items[lo:hi] from highest score to lowest (recursive)."""
    # Base case: a group of 0 or 1 people is already sorted.
    if hi - lo <= 1:
        return

    # Divide: cut the group in half.
    mid = (lo + hi) // 2
    record_step(steps, "split", items[:], lo, hi, lo, mid, None, None,
                f"Split positions {lo + 1}-{hi} into two groups: "
                f"{lo + 1}-{mid} (blue) and {mid + 1}-{hi} (orange).")

    # Conquer: sort each half the same way.
    merge_sort(items, lo, mid, steps)
    merge_sort(items, mid, hi, steps)

    # Combine: merge the two sorted halves back together.
    merge(items, lo, mid, hi, steps)


def sort_applicants(applicants):
    """Rank applicants from highest final score to lowest.

    Returns (ranked, steps). The original list is not changed. steps is the
    list of snapshots the animation plays back.
    """
    items = applicants[:]   # work on a copy
    steps = []
    merge_sort(items, 0, len(items), steps)
    record_step(steps, "done", items[:], 0, len(items), len(items), len(items),
                None, None, "Sorted! Everyone is ranked from highest score to lowest.")
    return items, steps


def count_comparisons(steps):
    """How many times two applicants were compared during the sort."""
    total = 0
    index = 0
    while index < len(steps):
        if steps[index]["kind"] == "compare":
            total += 1
        index += 1
    return total


# ---------------------------------------------------------------------------
# Step 4: drawing one step of the animation
# ---------------------------------------------------------------------------

LEGEND = (
    "<div style='font-size:13px;margin-bottom:10px;line-height:1.9'>"
    f"<span style='background:{BLUE};color:#fff;padding:2px 8px;border-radius:4px'>left group</span> "
    f"<span style='background:{ORANGE};color:#fff;padding:2px 8px;border-radius:4px'>right group</span> "
    f"<span style='background:{GREEN};color:#fff;padding:2px 8px;border-radius:4px'>merged (in order)</span> "
    f"<span style='background:{GREY};color:#222;padding:2px 8px;border-radius:4px'>not in this step</span> "
    f"<span style='background:{GOLD};color:#fff;padding:2px 8px;border-radius:4px'>shortlisted</span> "
    "<span style='border:3px solid #111;color:#111;padding:0 8px;border-radius:4px'>being compared / just placed</span>"
    "</div>"
)


def render_step(step, top_n):
    """Build the HTML picture for one step: one bar per applicant."""
    rows = ""
    position = 0
    for person in step["order"]:
        # Pick the bar colour from where this position sits in the step.
        tag = ""
        if step["kind"] == "done":
            if position < top_n:
                colour = GOLD
                tag = "★ shortlisted"
            else:
                colour = GREEN
        elif position < step["lo"] or position >= step["hi"]:
            colour = GREY
        elif position < step["merged_end"]:
            colour = GREEN
        elif position < step["left_end"]:
            colour = BLUE
        else:
            colour = ORANGE

        # A dark outline marks the people this step is actually about.
        outline = "3px solid transparent"
        if step["compare"] is not None and \
                (position == step["compare"][0] or position == step["compare"][1]):
            outline = "3px solid #111"
            tag = "◀ comparing"
        if step["placed"] is not None and position == step["placed"]:
            outline = "3px solid #111"
            tag = "◀ just placed"

        width = max(person["score"], 2)  # bar length matches the score
        rows += (
            "<div style='display:flex;align-items:center;gap:8px;margin:4px 0'>"
            f"<div style='width:22px;text-align:right;color:#555'>{position + 1}</div>"
            f"<div style='width:110px;overflow:hidden;white-space:nowrap;color:#111;"
            f"text-overflow:ellipsis'>{html.escape(person['name'])}</div>"
            "<div style='flex:1;background:#EEF0F3;border-radius:5px'>"
            f"<div style='width:{width}%;height:20px;background:{colour};"
            f"border:{outline};border-radius:5px;box-sizing:border-box'></div></div>"
            f"<div style='width:48px;text-align:right;color:#111'>{person['score']:.2f}</div>"
            f"<div style='width:105px;font-size:12px;font-weight:600;color:#111'>{tag}</div>"
            "</div>"
        )
        position += 1

    return ("<div style='background:#fff;color:#111;padding:14px;border-radius:10px;"
            "border:1px solid #D5D9E0;font-family:system-ui,sans-serif;font-size:14px'>"
            + LEGEND + rows + "</div>")


def step_caption(steps, index):
    """The line of text shown above the picture."""
    return f"**Step {index + 1} of {len(steps)}:** {steps[index]['message']}"


# ---------------------------------------------------------------------------
# Step 5: sample data and random data
# ---------------------------------------------------------------------------

FIRST_NAMES = ["Alex", "Priya", "Jordan", "Mei", "Lucas", "Amara", "Diego", "Hana",
               "Sam", "Olivia", "Kofi", "Elena", "Ravi", "Chloe", "Mateo", "Nora",
               "Tariq", "Isla", "Felix", "Yuki", "Grace", "Omar", "Leah", "Ben"]


def load_sample():
    """Read the sample applicants from data/sample_applicants.csv."""
    rows = []
    try:
        with open(SAMPLE_FILE, newline="", encoding="utf-8") as file:
            for record in csv.DictReader(file):
                rows.append([record["name"], float(record["gpa"]),
                             float(record["volunteer_hours"]),
                             float(record["essay_score"])])
    except (OSError, KeyError, ValueError):
        # If the file is missing or broken, fall back to two example rows.
        rows = [["Example A", 3.5, 40, 7], ["Example B", 3.9, 10, 8]]
    return rows


def random_applicants(count):
    """Make up `count` applicants so the app can be tried on fresh data."""
    if count is None:
        count = 8
    count = int(count)
    names = FIRST_NAMES[:]
    random.shuffle(names)
    rows = []
    for index in range(count):
        initial = random.choice("ABCDEFGHJKLMNPRSTW")
        rows.append([
            f"{names[index % len(names)]} {initial}.",
            round(random.uniform(2.0, MAX_GPA), 1),
            random.randint(0, 130),
            round(random.uniform(3, MAX_ESSAY) * 2) / 2,   # nearest 0.5
        ])
    return rows


# ---------------------------------------------------------------------------
# Step 6: what happens when the user clicks a button
# ---------------------------------------------------------------------------

def results_tables(ranked, top_n):
    """Build the 'top N' table and the 'full ranking' table."""
    full = []
    rank = 0
    for person in ranked:
        rank += 1
        # The score is written with 2 decimals so it matches the bars.
        full.append([rank, person["name"], f"{person['score']:.2f}", person["gpa"],
                     person["hours"], person["essay"]])
    return full[:top_n], full


def plural(count, word):
    """'1 applicant' but '2 applicants'."""
    if count == 1:
        return f"{count} {word}"
    return f"{count} {word}s"


def summary_text(ranked, steps, asked_top_n, top_n):
    """Explain the result to the user in plain English."""
    names = ""
    for index in range(top_n):
        if index > 0:
            names += ", "
        names += f"**{ranked[index]['name']}** ({ranked[index]['score']:.2f})"

    text = (f"### Result\nRanked **{plural(len(ranked), 'applicant')}** using "
            f"**{plural(count_comparisons(steps), 'comparison')}**.\n\n"
            f"**Shortlist (top {top_n}):** {names}\n\n")
    if asked_top_n > len(ranked):
        text += (f"You asked for the top {asked_top_n}, but there is only "
                 f"{plural(len(ranked), 'applicant')}, so everyone is shown.\n\n")
    text += ("Applicants with the same score stay in the order you entered them, "
             "because Merge Sort is a *stable* sort. Drag the **Replay step** "
             "slider to look at any step again.")
    return text


def run_sort(rows, asked_top_n, seconds_per_step, animate):
    """Check the input, sort it, and send the animation to the screen.

    This is a generator: every `yield` updates the page, which is how the
    animation plays one step at a time.
    """
    applicants, errors = parse_applicants(rows)

    # Bad input: show helpful messages and stop before sorting.
    if len(errors) > 0:
        message = "### ⚠️ Please fix this before sorting\n"
        for error in errors:
            message += f"- {error}\n"
        yield (message, "", gr.update(visible=False), [], "", [], [])
        return

    ranked, steps = sort_applicants(applicants)

    # If a slider box was left empty, fall back to a sensible value.
    if asked_top_n is None:
        asked_top_n = 3
    if seconds_per_step is None:
        seconds_per_step = 0.7

    # Top N cannot be bigger than the number of applicants.
    asked_top_n = int(asked_top_n)
    top_n = asked_top_n
    if top_n > len(ranked):
        top_n = len(ranked)

    # Remember the shortlist size so replaying the last step always matches
    # the result, even if the Top N slider is moved afterwards.
    steps[len(steps) - 1]["top_n"] = top_n

    # Play every step except the last one, pausing between them.
    if animate:
        index = 0
        while index < len(steps) - 1:
            yield (step_caption(steps, index), render_step(steps[index], top_n),
                   gr.update(visible=False), steps, "", [], [])
            time.sleep(seconds_per_step)
            index += 1

    # Last step: the finished ranking, the shortlist and the explanation.
    last = len(steps) - 1
    top_table, full_table = results_tables(ranked, top_n)
    yield (step_caption(steps, last), render_step(steps[last], top_n),
           gr.update(minimum=1, maximum=len(steps), value=len(steps), visible=True),
           steps, summary_text(ranked, steps, asked_top_n, top_n),
           top_table, full_table)


def animate_sort(rows, top_n, seconds_per_step):
    yield from run_sort(rows, top_n, seconds_per_step, True)


def instant_sort(rows, top_n, seconds_per_step):
    yield from run_sort(rows, top_n, seconds_per_step, False)


def show_step(steps, step_number):
    """Redraw one earlier step when the user drags the replay slider."""
    if steps is None or len(steps) == 0 or step_number is None:
        return "", ""
    index = int(step_number) - 1
    if index < 0:
        index = 0
    if index > len(steps) - 1:
        index = len(steps) - 1
    top_n = steps[len(steps) - 1]["top_n"]   # the shortlist size used for this sort
    return step_caption(steps, index), render_step(steps[index], top_n)


def add_blank_row(rows):
    """Add an empty row to the bottom of the table for a new applicant."""
    if rows is None:
        rows = []
    return list(rows) + [["", None, None, None]]


# ---------------------------------------------------------------------------
# Step 7: the page layout
# ---------------------------------------------------------------------------

INTRO = f"""
# 🎓 Scholarship Shortlist: Merge Sort, step by step

A committee has to pick the top applicants for a scholarship. This app gives every
applicant a **final score**, ranks them with **Merge Sort**, and shows you every step.

**How to use it**
1. Edit the table: click a cell to change it, or use the buttons under the table to add a row, load the sample, or generate random applicants.
2. Choose how many people make the shortlist (**Top N**).
3. Click **Sort and animate** and watch the bars move into order.

**Final score (out of 100)** = (GPA ÷ {MAX_GPA} × {GPA_POINTS}) + (essay ÷ {MAX_ESSAY} × {ESSAY_POINTS}) + (volunteer hours ÷ {HOURS_CAP} × {HOURS_POINTS}).
GPA is worth the most, then the essay, then volunteering. Hours above {HOURS_CAP} do not earn extra points.
"""

HOW_IT_WORKS = """
**What Merge Sort is doing**
- **Split:** cut the list in half, again and again, until every group has one person.
- **Compare:** look at the first person in the blue group and the first in the orange group.
- **Place:** the higher score moves into the next free position and turns green.
- Repeat until the two groups are merged, then merge bigger and bigger groups.
"""

with gr.Blocks(title="Scholarship Shortlist - Merge Sort") as demo:
    gr.Markdown(INTRO)

    with gr.Row():
        # Left side: the input.
        with gr.Column(scale=1):
            table = gr.Dataframe(
                value=load_sample(),
                headers=TABLE_HEADERS,
                datatype=["str", "number", "number", "number"],
                column_count=4,
                type="array",
                interactive=True,
                label=f"Applicants (up to {MAX_APPLICANTS}). Click a cell to edit it.",
            )
            with gr.Row():
                add_row_button = gr.Button("➕ Add a row")
                sample_button = gr.Button("Load sample applicants")
                random_button = gr.Button("Generate random")
            random_count = gr.Slider(2, MAX_APPLICANTS, value=8, step=1,
                                     label="How many applicants 'Generate random' makes")
            top_n_slider = gr.Slider(1, MAX_APPLICANTS, value=3, step=1,
                                     label="Top N (size of the shortlist)")
            speed_slider = gr.Slider(0.1, 2.0, value=0.7, step=0.1,
                                     label="Animation speed (seconds per step)")
            with gr.Row():
                animate_button = gr.Button("▶ Sort and animate", variant="primary")
                instant_button = gr.Button("Skip to result")
            gr.Markdown("*Skip to result* also stops an animation that is still playing.")
            gr.Markdown(HOW_IT_WORKS)

        # Right side: the animation.
        with gr.Column(scale=1):
            caption = gr.Markdown("Click **Sort and animate** to start.")
            picture = gr.HTML()
            replay_slider = gr.Slider(1, 2, value=1, step=1, visible=False,
                                      label="Replay step (drag to look at any step again)")

    # Below: the answer to the problem.
    summary = gr.Markdown()
    with gr.Row():
        top_table = gr.Dataframe(
            headers=["Rank", "Name", "Final score", "GPA", "Hours", "Essay"],
            label="Shortlist (top N)", interactive=False)
        full_table = gr.Dataframe(
            headers=["Rank", "Name", "Final score", "GPA", "Hours", "Essay"],
            label="Full ranking", interactive=False)

    saved_steps = gr.State([])   # remembers the steps so they can be replayed

    # Connect the buttons and sliders to the functions above.
    outputs = [caption, picture, replay_slider, saved_steps, summary,
               top_table, full_table]
    # show_progress="hidden" stops Gradio from greying out the picture while
    # the animation is playing.
    # concurrency_limit lets several people watch an animation at the same
    # time instead of waiting in a queue behind each other.
    animation = animate_button.click(animate_sort,
                                     [table, top_n_slider, speed_slider], outputs,
                                     show_progress="hidden", concurrency_limit=10)
    # cancels=[animation] stops a running animation so its old frames cannot
    # draw over the finished result.
    instant_button.click(instant_sort, [table, top_n_slider, speed_slider], outputs,
                         show_progress="hidden", cancels=[animation])
    add_row_button.click(add_blank_row, table, table)
    sample_button.click(load_sample, None, table)
    random_button.click(random_applicants, random_count, table)
    replay_slider.input(show_step, [saved_steps, replay_slider],
                        [caption, picture], show_progress="hidden")


if __name__ == "__main__":
    # Render tells the app which port to use through the PORT variable.
    demo.launch(
        server_name="0.0.0.0",
        server_port=int(os.environ.get("PORT", 7860)),
    )
