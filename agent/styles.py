"""The 13 looks. `reel` looks are also published as short videos. `slides` is how many slides a look uses, `max` the longest slide in characters."""
STYLES = {
    "crt":        dict(reel=True, slides=3, max=60,  photo=False, brief="Red television screen, blocky glowing capitals. Blunt. One thought cut into 3 parts."),
    "highlight":  dict(slides=2, max=130, photo=False, brief="A line marked with a yellow highlighter in an old book. Slide 1 is a literary sentence that stops too early. Slide 2 finishes it."),
    "dictionary": dict(slides=2, max=80,  photo=False, brief="Extreme close-up of one word in a dictionary. Each slide is WORD, a line break, then a short definition that stings. The 2 slides answer each other. The word has at most 11 letters."),
    "message":    dict(reel=True, slides=4, max=80,  photo=False, brief="An unsent text on an old phone. Lowercase, short, how people really text. Also give \"to\": who it is addressed to, at most 14 characters."),
    "paint":      dict(slides=2, max=60,  photo=False, brief="Scratched by hand into paint in a sketchbook. Capitals. Slide 1 is the accusation, slide 2 the answer."),
    "stamp":      dict(slides=2, max=60,  photo=False, brief="Uneven ink stamped on a concrete wall. Capitals. A plain observation, then the part nobody says."),
    "list":       dict(tools=True, slides=1, max=260, photo=False, brief="A sheet pinned to a noticeboard with two columns. The slide is: LEFT TITLE | RIGHT TITLE on line 1, then 4 lines of: left item | right item. Titles have at most 16 characters, items at most 32."),
    "vhs":        dict(reel=True, slides=5, max=75,  photo=True,  brief="Stills from a home video with subtitles. Tell one small remembered scene, one line per slide."),
    "typewriter": dict(reel=True, slides=3, max=130, photo=False, brief="A typed page on grey paper. Confession or list, with line breaks."),
    "photocopy":  dict(slides=2, max=50,  photo=True,  brief="Harsh black and white photocopy with huge condensed capitals. Statement, then turn."),
    "note":       dict(slides=4, max=70,  photo=True,  brief="Handwritten over a flash photo. Casual, like a note to a friend."),
    "broken":     dict(slides=2, max=90,  photo=False, brief="Italic words on a dark colour, broken over 3 to 7 very short lines, with empty lines as pauses. Slide 2 turns it."),
    "card":       dict(slides=5, max=105, photo=False, tools=True, brief="Index cards people save. Slide 1 names the exact moment it is for. Slides 2 to 5 are one doable instruction each. Give a topic of at most 30 characters, it is printed on every card."),
    "summer":     dict(slides=7, max=150, photo=False, brief="The page's signature look: a letter from Summer, a warm friend. Slide 1 says who the letter is for, or the wish. Slides 2 to 6 each stand alone, because people share single slides: a wish (I hope, May), or one thing Summer noticed, always with one exact ordinary detail. Slide 7 is one small thing to do tonight and a goodbye. The program signs it."),
}
