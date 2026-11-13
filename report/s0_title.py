from docx.shared import Pt
from rlib import BLUE, GREY, _set_font


def build(c):
    d = c.doc
    p = d.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run('Multi-Robot Systems, AY 2026-2027')
    _set_font(r, 'Arial', size=9.5, color=GREY)
    p = d.add_paragraph()
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run('Flocking and navigation of a robot swarm')
    _set_font(r, 'Arial', size=22, bold=True, color=BLUE)
    p = d.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    r = p.add_run('Joint report for laboratory exercises 1 and 2')
    _set_font(r, 'Arial', size=12.5, color=GREY)
    c.p('**Group:** [group number]      **Members:** [name 1], [name 2], [name 3]      **Date:** November 2026', space_after=2, size=9.5)
    c.p('**Simulation video:** [link, see {sec:video}]', space_after=8, size=9.5)

    c.unnumbered_heading('Summary', level=2)
    c.p('In Lab 1 we built a swarm of ten simulated robots that move together using Reynolds\' three rules (separation, '
        'alignment and cohesion), and we tested how each parameter changes the swarm. In Lab 2 we added obstacle '
        'avoidance and navigation to a goal point, and tested the swarm on four maps. When the swarm plans its route '
        'around the walls (path mode), it reached the goal on every map, with all ten robots stopped within 1 m of it, '
        'and no robot touched a wall or another robot. When it simply heads straight for the goal, it gets stuck behind '
        'the walls of both mazes. Sections 1 and 2 describe the system and the methods, Section 3 covers Lab 1, '
        'Section 4 covers Lab 2, and the video, the code and the conclusion follow.')
