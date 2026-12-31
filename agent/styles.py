"""The page has one look: flat colour, one typeface, the name at the foot. `slides` is (fewest, most), `max` the longest slide in characters."""
STYLES = {
    "summer": dict(slides=(7, 7), max=110, photo=False, brief="A letter from Summer. Slide 1 says who the letter is for, or the wish. Slides 2 to 6 each stand alone: one plain sentence, a wish (I hope) or one thing Summer noticed. No jokes stacked on top, no clever second sentence. Slide 7 is one small thing to do tonight. The program signs it."),
    "plain":  dict(slides=(3, 6), max=110, photo=False, brief="A short thought in 3 to 6 slides. Slide 1 is one recognisable moment in plain words. One short sentence per slide. The last slide is a warm wish that starts with I hope, or one small thing to do. For tools: slide 1 names the exact moment, then one doable step per slide, 5 slides."),
    "reel":   dict(slides=(4, 6), max=90, photo=False, reel=True, brief="A short video where the words appear line by line. 4 to 6 very short sentences that tell one small moment, the last one a warm wish that starts with I hope."),
}
