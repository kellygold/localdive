"""The words of the instant commands in eight languages.

Every value is a regular expression for text without accents in lower case, because commands.fold
prepares the request like that. commands.py puts the words into its sentence patterns.
"""

# Shared, because "clique" is French and Portuguese, and "abre" is Spanish and Portuguese.
_ROMANCE_PRONOUNS = (
    "l[oaei]|ello|eso|esto|es[et]e|est[ea]|algo|todo|aqui|ahi|alli|me|mi|moi|che|que"
    "|ca|cela|ceci|ici|la-bas|quelque chose|tout|celui-ci|celle-ci|y|dessus|dedans|la-dessus"
    "|quest[oa]|quell[oa]|qui|qualcosa|tutto|cio|sopra"
    "|[oa]|isso|isto|ali|tudo|el[ea]|nisso|nisto|nel[ea]"
)
_ROMANCE_MINE = (
    "(?:mis?|tus?|sus?|mon|mes|ton|tes|votre|vos|(?:il |la |i |le )?(?:mi[oae]|miei|tu[oae]|tuoi)"
    "|meus?|minhas?|seus?|suas?|lo que|ce qu[ei]|quello che|cio che|o que) |ce qu'"
)

ENGLISH = {
    "the": "the |a |an |this |that ",
    "please": (
        r"please|kindly|just|now|first|ok(?:ay)?|hey|hi|so|localdive|(?:can|could|would|will) you"
        r"|(?:i want|i need|i(?: woul|')d like)(?: you)? to|let'?s|go ahead and|help me(?: to)?"
    ),
    "thanks": "please|thanks|thank you|for me|will you",
    "then": "(?:and )?(?:then|after that|afterwards|next(?! to)|finally|lastly)",
    "and": "and|&",
    "at": "on|at|to",
    "pronoun": (
        "(?:it|this|that|them|these|those|there|here|something|anything|everything|one|thing"
        "|stuff|me|you|what|him|her)(?: again| now| too| first| once more)?"
    ),
    # Words for a place that only the sentence before explains.
    "in_it": "(?:in|into|in to|inside|within|on) (?:it|there|that|this|them)",
    "by_it": (
        "(?:next to|beside|near|under|underneath|below|above|over|behind|after|before|of|on|to"
        "|by|from|with) (?:it|that|this|them|there|these|those)"
    ),
    "over_there": "here|there",
    "unsure": (
        "if|unless|until|when|as soon as|once the|without|except|instead of|but|because|whether"
        "|every|each|any|both|all the|whichever|whatever|yesterday|(?<=\\w )(?:i|we|you)"
    ),
    # Shortcuts that are a whole sentence.
    "copy": r"copy(?: (?:it|this|that|the (?:selection|selected text|text)))?",
    "paste": r"paste(?: (?:it|this|that|here|it here|the (?:text|clipboard)))?",
    "cut": r"cut(?: (?:it|this|that|the (?:selection|selected text|text)))?",
    "undo": r"undo(?: (?:it|this|that|the last (?:action|change|step)))?",
    "redo": r"redo(?: (?:it|this|that|the last (?:action|change|step)))?",
    "save": (
        r"save(?: (?:it|this|that|(?:the|this|my) (?:file|document|page|changes|work|note)))?"
    ),
    "select_all": r"select (?:all|everything|all (?:the )?text|the (?:whole|entire) text)",
    "new_tab": r"(?:open )?(?:a |another )?new tab|open another tab",
    "close_tab": r"close (?:the |this )?(?:current )?tab",
    "reload": r"(?:refresh|reload)(?: (?:the |this )?(?:page|site|website|tab))?",
    "back": (
        r"(?:go |navigate |move )?back(?: (?:one|a) (?:page|screen|step))?"
        r"|(?:go |return |go back |back )to the (?:previous|last) (?:page|screen|view)"
        r"|go back to where i was"
    ),
    "forward": r"(?:go |navigate |move )?forward(?: (?:one|a) (?:page|screen|step))?",
    # Mouse.
    "click": r"(?:left[- ]?)?click(?: on)?|tap(?: on)?",
    "double": r"double[- ]?(?:click|tap)(?: on)?",
    "right": (
        r"(?:right|secondary)[- ]?click(?: on)?|open the (?:context|right[- ]click) menu"
        r" (?:of|for|on)"
    ),
    "pick": "select|choose|pick",
    "from": "from|in",
    "drag": "drag(?: and drop)?",
    "shift": "move|put",
    "folder": "folder|directory|trash|bin",
    "onto": "to|onto|on to|into|in",
    "over": "on|over",
    # Keys.
    "press": "press|hit|push",
    "press_at": "on ",
    "key": "keys?|key combination|shortcut",
    # State and values.
    "turn_on": r"(?:turn|switch|toggle) on|enable|activate",
    "turn_off": r"(?:turn|switch|toggle) off|disable|deactivate",
    "turn": "turn|switch|toggle|set|put",
    "on": "on",
    "off": "off",
    "flip": "toggle|flip",
    "check": "check|mark",
    "tick": "tick",
    "uncheck": "uncheck|untick|unmark|deselect|unselect",
    "box": "(?:check ?)?box|check ?mark|option",
    "set": "set(?! up)|change|adjust|switch",
    "to": "to|as",
    "move": "move|drag|put|turn|raise|lower|increase|decrease|reduce|bring|slide",
    "fill": r"fill(?: in| out)?",
    "with": "with|by",
    "replace": r"(?:replace|change) (?:the )?(?:text|content|contents|value) (?:in|of|inside)",
    "clear": "clear|empty|erase the text (?:in|from|of)|delete the text (?:in|from|of)",
    # Text.
    "type": "type(?: in| out)?|key in",
    "note": "write",
    "enter": "enter|input|insert|put",
    "into": "into|in to|inside",
    "in": "in|on|to|at",
    "in_browser": r"(?:in|with|using) (?:(?:my|the|a|your) )?(?:(?:web|default) ?)?browser",
    "field": (
        "field|box|bar|editor|area|input|form|window|document|cell|app|textbox|chat|prompt|note"
        "|notepad|textedit|terminal|console|search|line|dialog"
    ),
    "word": "the (?:words?|texts?|phrase|sentence|letters?|numbers?|following)(?: text)?",
    "no_text": (
        "(?:it|this|that|my|your|his|her|their|our|something|anything|the same)(?![\\w']).*"
        "|the (?:password|username|user name|code|address|date|time|name|number|answer|result"
        "|text|url|link|message|email|title)\\b.*"
    ),
    "no_note": "(?:a|an|some|me|down|about|the|to|on|for|back|code)\\b.*",
    # Search.
    "search": "search(?: for)?|look for",
    "find": "find",
    "web": "(?:on |in )?(?:the (?:web|internet)|online)",
    "search_web": "search (?:the web|the internet|online|the net) for|web search for|look up",
    # "Google aç" and "Google starten" open the app.
    "google": "google(?: for)?(?! (?:ac|kapat|offnen|starten|schliessen)[ .!]*$)",
    "here": "(?:on|in) (?:this|the) (?:page|site|website|app|window|document|list)",
    "search_at": "on|in|with|using",
    # Apps, pages and windows.
    "open": "open(?: up)?|launch|start|run|bring up|pull up|fire up",
    "goto": (
        "go(?: over)? to|navigate to|head (?:over )?to|visit|browse to|jump to|take me to"
        "|bring me to"
    ),
    "switch": "switch(?: over)? to|change to|focus(?: on)?",
    "front": "to (?:the )?(?:front|foreground)",
    "bring": "bring",
    "mode": r"(?:\w+ ){0,2}(?:mode|theme)",
    "tab": "tab|page|view|screen|section|panel",
    "close": "close|quit|exit",
    "minimize": "minimi[sz]e",
    "window": "(?:(?:current|active|front) )?window",
    "window_of": "window (?:of )?",
    "popup": "(?:menu|dialog|dialog box|pop-?up|popover|context menu)",
    "app": "app|application|program",
    # Scrolling and waiting.
    "scroll_down": "(?:scroll|move|go) (?:the page )?down(?:wards?)?|scroll",
    "scroll_up": "(?:scroll|move|go) (?:the page )?up(?:wards?)?",
    "scroll_left": "scroll (?:to the )?left",
    "scroll_right": "scroll (?:to the )?right",
    "scroll_bottom": (
        "(?:scroll|go|jump)(?: all the way)?(?: down)?(?: to)? (?:the )?(?:very )?(?:bottom|end)"
        "(?: of (?:the|this) (?:page|list|document|window))?|scroll all the way down"
    ),
    "scroll_top": (
        "(?:scroll|go|jump)(?: all the way)?(?: back)?(?: up)?(?: to)? (?:the )?(?:very )?"
        "(?:top|beginning|start)(?: of (?:the|this) (?:page|list|document|window))?"
        "|scroll all the way up"
    ),
    "scroll_to": "scroll(?: down| up)? (?:to|until you (?:see|find))",
    "scroll_in": "in|on|inside|within",
    "some": "a (?:bit|little)(?: bit)?|slightly|more|further|a bit more",
    "many": "a lot|much|far",
    "times": "times?",
    "pages": "pages?|screens?",
    "wait": "wait(?: for)?|pause(?: for)?",
    "moment": (
        "wait(?: (?:a|one) (?:moment|bit|little)| a little bit)?"
        "|wait (?:for|until) the (?:page|app|window|screen) (?:to load|is ready|has loaded|loads)"
    ),
    "second": "seconds?|secs?|s",
    "minute": "minutes?|mins?",
    # Pointing.
    "where": r"where(?:'s| is| are)|point(?: me)? (?:at|to)|highlight|locate",
    "where_end": "(?:located|on (?:the|my) screen)",
    "show_where": "show me where",
    "is": "is|are",
    "show": "show me|find",
    "where_do": (
        "(?:show me )?where (?:(?:can|do|should|would|could) i|i can|to)"
        "(?: (?:click|go|press|tap) to)?"
        " (?:change|find|see|set|adjust|open|turn on|turn off|enable|disable|select|edit|view"
        "|check|access|get to)"
    ),
    "once": "once",
    "twice": "twice",
    # Small words.
    "of": "of|in",
    "for": "for|next to|called|named|labell?ed",
    "not": "not|never",
    "no_name": (
        "(?:by|with|from|for|as|of|or|to|into|at|out|up|about)(?: .+)?|(?:all of|most) .+|.+ ones?"
    ),
    # Part of a name only with a capital letter: "click All" and "click my account".
    "vague": r"(?:my|your|our|his|her|what(?:ever)?) |all(?: \w+s)?$",
    "scroll": "scroll|move",
    "down": "down(?:wards?)?",
    "up": "up(?:wards?)?",
}

GERMAN = {
    "the": "der |die |das |den |dem |des |ein |eine |einen |einem |einer |diese[nmrs]? ",
    "please": (
        r"bitte|mal|jetzt|zuerst|ok(?:ay)?|hey|hallo|localdive|(?:kannst|konntest|wurdest) du"
        r"|(?:konnen|konnten|wurden) sie|ich (?:mochte|will)(?:,? dass du)?|lass uns"
    ),
    "thanks": "bitte|danke|fur mich|mal",
    "then": "(?:und )?(?:dann|danach|anschliessend|anschließend|als nachstes|zum schluss|zuletzt)",
    "and": "und|&",
    "at": "auf|zu|zum|zur",
    "pronoun": (
        "es|das|dies|dieses|sie|ihn|dort|hier|etwas|alles|darauf|das da|ihm|mich|mir|was|jemand"
    ),
    "in_it": (
        "(?:(?:da|dort|hier) )?(?:hinein|herein|rein|drin)|dar(?:in|ein)|in (?:ihm|ihn|es|sie"
        "|ihr)"
    ),
    "by_it": (
        "daneben|darunter|daruber|dahinter|davor|danach|dabei|darauf|(?:neben|unter|uber"
        "|hinter|vor|bei|von) (?:ihm|ihr|ihnen)"
    ),
    "over_there": "hier|dort",
    "unsure": (
        "wenn|falls|ausser|außer|ohne|statt|anstatt|aber|weil|ob|jede[nrs]?|bis"
        "|sobald|alle|gestern"
    ),
    "vague": r"(?:mein|dein|unser)(?:e[nmrs]?)? |was |alle(?: \w+)?$",
    "copy": (
        r"(?:das |den text |die auswahl )?kopieren"
        r"|kopier(?:e|en sie)?(?: (?:das|es|den text|die auswahl))?"
    ),
    "paste": (
        r"(?:das |es |den text )?einfugen|fug(?:e|en sie)(?: (?:das|es|den text))?(?: hier)? ein"
    ),
    "cut": (
        r"(?:das |den text )?ausschneiden|schneid(?:e|en sie)(?: (?:das|es|den text))? aus"
    ),
    "undo": (
        r"ruckgangig(?: machen)?|das ruckgangig machen"
        r"|mach(?:e|en sie)?(?: (?:das|es|die letzte (?:aktion|anderung)))? ruckgangig"
    ),
    "redo": r"wiederholen|wiederherstellen",
    "save": (
        r"(?:das |die datei |das dokument )?speichern"
        r"|speicher(?:e|n sie)?(?: (?:das|es|die datei|das dokument|die anderungen))?"
    ),
    "select_all": (
        r"alles (?:auswahlen|markieren)|wahl(?:e|en sie)? alles aus|markier(?:e|en sie) alles"
    ),
    "new_tab": (
        r"(?:ein |einen )?neue[rn]? tab(?: offnen)?|offne(?:n sie)? einen neuen tab"
    ),
    "close_tab": (
        r"(?:den |diesen )?tab schliessen|(?:den )?tab schließen|schlie(?:ss|ß)(?:e"
        r"|en sie) (?:den|diesen) tab"
    ),
    "reload": (
        r"(?:die )?seite (?:neu laden|aktualisieren)|lad(?:e|en sie) die seite neu"
        r"|aktualisier(?:e|en sie) die seite"
    ),
    "back": (
        r"zuruck(?:gehen)?|geh(?:e|en sie)? (?:eine seite )?zuruck"
        r"|(?:geh(?:e|en sie)? )?zuruck zur (?:vorherigen|letzten) seite"
    ),
    "forward": r"vorwarts|geh(?:e|en sie)? (?:vorwarts|vor|eine seite vor)",
    "click": r"klick(?:e|en sie)?(?: auf| in)?|tipp(?:e|en sie)? auf",
    "double": (
        r"doppelklick(?:e|en sie)?(?: auf)?|(?:klick(?:e|en sie)?|mach(?:e|en sie)? einen)"
        r" (?:doppel(?:t|klick)|zweimal) auf"
    ),
    "right": (
        r"rechtsklick(?:e|en sie)?(?: auf)?|klick(?:e|en sie)?"
        r" (?:mit der rechten maustaste|rechts) auf|mach(?:e|en sie)? einen rechtsklick auf"
    ),
    "pick": r"wahl(?:e|en sie)?|markier(?:e|en sie)?",
    "from": "aus|in|von",
    "drag": r"zieh(?:e|en sie)?",
    "shift": r"verschieb(?:e|en sie)?",
    "folder": r"\w*ordner|papierkorb",
    "onto": "auf|in|zu|zum|zur|nach|uber",
    "press": r"druck(?:e|en sie)?|betatig(?:e|en sie)?",
    "press_at": "auf ",
    "key": "tasten?|tastenkombination",
    "turn_on": r"aktivier(?:e|en sie)?",
    "turn_off": r"deaktivier(?:e|en sie)?",
    "turn": r"schalt(?:e|en sie)?|mach(?:e|en sie)?|stell(?:e|en sie)?",
    "on": "ein|an",
    "off": "aus|ab",
    "flip": r"schalt(?:e|en sie)? um",
    "tick": r"setz(?:e|en sie)? (?:das hakchen|einen haken|den haken) (?:bei|in|fur)",
    "uncheck": r"entfern(?:e|en sie)? (?:das hakchen|den haken) (?:bei|von|in|fur)",
    "box": "kastchen|kontrollkastchen|option|hakchen",
    "set": r"setz(?:e|en sie)?|stell(?:e|en sie)?|ander(?:e|n sie)|wechs(?:le|eln sie)",
    "to": "auf|zu|in",
    "move": r"stell(?:e|en sie)?|setz(?:e|en sie)?|schieb(?:e|en sie)?|dreh(?:e|en sie)?",
    "fill": r"full(?:e|en sie)?",
    "with": "mit|durch",
    "replace": r"ersetz(?:e|en sie)? (?:den text|den inhalt) (?:in|im|von|vom)",
    "clear": r"leer(?:e|en sie)?",
    "type": r"tipp(?:e|en sie)?",
    "note": r"schreib(?:e|en sie)?",
    "enter": r"gib|geben sie|trag(?:e|en sie)?",
    "into": "in|ins|im",
    "in": "in|ins|im|auf|an",
    "in_browser": r"im browser|in (?:mein|dein|d|ein)em browser",
    "field": (
        r"\w*feld|\w*box|\w*leiste|\w*zeile|bereich|\w*editor|dokument|fenster|chat|terminal"
        "|formular|suche|notizblock"
    ),
    "word": "(?:das wort|die worter|den text|den satz|die zahl|folgendes)",
    "no_text": (
        "(?:es|das|dies|mein|meine[nm]?|dein|deine[nm]?|etwas|dasselbe|mir|uns|ihm|ihr)\\b.*"
        "|(?:das passwort|den namen|die adresse|den code|das datum|die uhrzeit)\\b.*"
    ),
    "no_note": "(?:ein|eine|einen|einem|mir|uber|der|die|das|den|dem|an|auf)\\b.*",
    "search": r"such(?:e|en sie)?(?: nach)?",
    "find": r"find(?:e|en sie)?",
    "web": "(?:im (?:internet|web|netz)|online)",
    "search_web": r"such(?:e|en sie)? (?:im (?:internet|web|netz)|online) nach",
    "here": "(?:auf|in) (?:dieser|der) (?:seite|app|liste)|(?:im|in diesem) (?:fenster|dokument)",
    "search_at": "auf|bei|mit|in",
    "open": r"offne(?:n sie)?|start(?:e|en sie)?|ruf(?:e|en sie)?",
    "goto": (
        r"geh(?:e|en sie)? (?:zu|zum|zur|auf|nach|in die|ins)|navigier(?:e|en sie)? zu"
        r"|besuch(?:e|en sie)?"
    ),
    "switch": r"wechs(?:el|le|eln sie) (?:zu|zum|zur|auf)",
    "front": "(?:in den|nach) (?:vordergrund|vorne)",
    "bring": r"bring(?:e|en sie)?|hol(?:e|en sie)?",
    "mode": r"(?:\w+ ){0,2}(?:\w*modus|\w*design)",
    "tab": "tab|registerkarte|reiter|seite|ansicht",
    "close": r"schlie(?:ss|ß)(?:e|en sie)?|beend(?:e|en sie)?",
    "minimize": r"minimier(?:e|en sie)?",
    "window": "(?:aktuelle |aktive )?fenster",
    "window_of": "fenster (?:von |vom )?",
    "popup": "menu|dialog|dialogfenster|popup|kontextmenu",
    "app": "app|anwendung|programm",
    "scroll_down": (
        r"(?:scroll(?:e|en sie)?|blatter(?:e|n sie)?)(?: die seite)?"
        r"(?: (?:nach unten|runter|herunter|weiter))?|nach unten scrollen|runterscrollen"
    ),
    "scroll_up": (
        r"(?:scroll(?:e|en sie)?|blatter(?:e|n sie)?)(?: die seite)?"
        r" (?:nach oben|hoch|rauf|hinauf)|nach oben scrollen|hochscrollen"
    ),
    "scroll_left": r"scroll(?:e|en sie)? nach links",
    "scroll_right": r"scroll(?:e|en sie)? nach rechts",
    "scroll_bottom": (
        r"(?:scroll(?:e|en sie)?|geh(?:e|en sie)?) (?:ganz nach unten|(?:bis )?(?:zum"
        r"|ans) (?:seiten)?ende"
        r"(?: der (?:seite|liste))?|bis (?:ganz )?nach unten)"
    ),
    "scroll_top": (
        r"(?:scroll(?:e|en sie)?|geh(?:e|en sie)?) (?:ganz nach oben|(?:bis )?(?:zum"
        r"|an den) (?:seiten)?anfang"
        r"(?: der (?:seite|liste))?|bis (?:ganz )?nach oben)"
    ),
    "scroll_to": (
        r"scroll(?:e|en sie)?(?: nach (?:unten|oben)| runter| hoch)? (?:bis )?(?:zu|zum|zur)"
    ),
    "scroll_in": "in|im|auf",
    "some": "ein (?:bisschen|wenig|stuck)|etwas|weiter|noch ein (?:bisschen|stuck)",
    "many": "viel|weit",
    "times": "mal",
    "pages": "seiten?",
    "wait": r"wart(?:e|en sie)?",
    "moment": (
        r"wart(?:e|en sie)?(?: (?:einen|kurz|einen kurzen)(?: moment| augenblick)?| kurz)?"
        r"|wart(?:e|en sie)?,? bis die seite geladen ist"
    ),
    "second": "sekunden?|sek",
    "minute": "minuten?",
    "where": r"wo (?:ist|sind|finde ich|befindet sich)|zeig(?:e|en sie)? auf",
    "where_end": "(?:auf dem bildschirm)",
    "show_where": r"zeig(?:e|en sie)? mir,? wo",
    "is": "ist|sind",
    "show": r"zeig(?:e|en sie)? mir|find(?:e|en sie)?",
    "where_do": r"(?:zeig(?:e|en sie)? mir,? )?wo (?:kann ich|ich)",
    "once": "einmal",
    "twice": "zweimal",
    "of": "von|vom|der|des|in|im",
    "for": "nach|fur|neben|namens",
    "not": "nicht|nie|niemals|keine?[nrs]?",
    "no_name": "mit|von|fur|als|oder|nach|um|zu|neben|unter|uber|im|in|ins|auf|aus|bei|an",
    "filler": "bitte|mal|doch|dann|jetzt|einfach|nun",
    "scroll": r"scroll(?:e|en sie)?|beweg(?:e|en sie)?",
    "down": "nach unten|runter|herunter",
    "up": "nach oben|hoch|rauf",
    # Print is drucke and press is drücke. Without accents both look the same.
    # "Nicht speichern" is a button, "nicht auf OK" forbids something.
    "never": r"\bdruck(?:e|en)?\b|\bnicht (?:an|auf|zu|aus|die|den|das|der|dem|in)\b",
}

SPANISH = {
    "the": "el |la |los |las |un |una |al |del |este |esta |ese |esa ",
    "please": (
        r"por favor|ahora|ok|oye|hola|localdive|me (?:puedes|podrias)"
        r"|(?:puedes|podrias|puede|podria)|quiero(?: que)?|necesito|quisiera|vamos a|solo"
    ),
    "thanks": "por favor|gracias",
    "then": "(?:y )?(?:luego|despues|entonces|a continuacion|por ultimo|finalmente)",
    "and": "y|e|&",
    "at": "en|a|sobre",
    "pronoun": _ROMANCE_PRONOUNS,
    "vague": _ROMANCE_MINE,
    "in_it": "(?:ahi |alli )?(?:dentro|adentro)|(?:dentro de|en) (?:el|ella|ellos|eso|esto)",
    "by_it": "al lado|debajo|encima|detras",
    "over_there": "aqui|ahi|alli",
    "unsure": "si|salvo|excepto|sin|en vez de|en lugar de|pero|porque|cada|hasta que",
    "copy": r"copia(?:r|lo)?(?: (?:eso|esto|el texto|la seleccion))?",
    "paste": r"pega(?:r|lo)?(?: (?:eso|esto|aqui|el texto))?",
    "cut": r"corta(?:r|lo)?(?: (?:eso|esto|el texto|la seleccion))?",
    "undo": r"desha(?:z|cer|zlo)(?: (?:eso|esto|la ultima accion|el ultimo cambio))?",
    "redo": r"reha(?:z|cer|zlo)(?: (?:eso|esto))?",
    "save": r"guarda(?:r|lo)?(?: (?:eso|esto|el (?:archivo|documento)|los cambios))?",
    "select_all": r"selecciona(?:r|lo)? todo(?: el texto)?",
    "new_tab": r"(?:abr(?:e|ir) )?(?:una )?nueva pestana|abr(?:e|ir) una pestana nueva",
    "close_tab": r"(?:cierra|cerrar) (?:la|esta) pestana",
    "reload": r"(?:recarga|recargar|actualiza|actualizar|refresca) (?:la|esta) pagina",
    "back": (
        r"atras|(?:ve|ir|vuelve|volver|regresa|regresar)(?: hacia)? atras|vuelve|volver|regresa"
        r"|(?:vuelve|volver|regresa|regresar|ve) a la pagina anterior"
    ),
    "forward": r"adelante|(?:ve|ir)(?: hacia)? adelante",
    "click": (
        r"(?:haz|hacer|haga|da|dale|dar) clic(?:k)?(?: (?:en|sobre))?|clic(?:k)? en"
        r"|toca(?:r)?(?: en)?|pincha(?:r)? en"
    ),
    "double": r"(?:haz |hacer |haga |da )?doble clic(?:k)?(?: (?:en|sobre))?",
    "right": (
        r"(?:haz |hacer |haga |da )?clic(?:k)? (?:derecho|con el boton derecho)(?: (?:en|sobre))?"
    ),
    "pick": r"selecciona(?:r)?|elige|elegir|escoge|escoger",
    "from": "de|en|del",
    "drag": r"arrastra(?:r)?",
    "shift": "mueve|mover",
    "folder": "carpeta|papelera",
    "onto": "a|hasta|hacia|sobre|en|al",
    "press": r"pulsa(?:r)?|presiona(?:r)?|aprieta|oprime",
    "press_at": "en ",
    "key": "teclas?|combinacion de teclas",
    "turn_on": r"activa(?:r)?|enciende|encender|habilita(?:r)?|prende",
    "turn_off": r"desactiva(?:r)?|apaga(?:r)?|deshabilita(?:r)?",
    "turn": "pon|poner|deja",
    "on": "encendido|activado",
    "off": "apagado|desactivado",
    "flip": "alterna|alternar",
    "check": r"marca(?:r)?",
    "uncheck": r"desmarca(?:r)?",
    "box": "casilla|opcion",
    "set": r"cambia(?:r)?|pon|poner|ajusta(?:r)?|establece(?:r)?|configura(?:r)?",
    "to": "a|en|al|como",
    "move": r"sube|subir|baja(?:r)?|pon|poner|ajusta(?:r)?|mueve|mover",
    "fill": r"rellena(?:r)?|completa(?:r)?",
    "with": "con|por",
    "replace": r"(?:reemplaza|sustituye|cambia)(?:r)? el (?:texto|contenido) (?:de|del|en)",
    "clear": r"borra(?:r)? el texto (?:de|del|en)|vacia(?:r)?",
    "type": r"teclea(?:r)?",
    "note": r"escrib(?:e|ir|a)",
    "enter": r"introduc(?:e|ir)|ingresa(?:r)?|inserta(?:r)?|pon",
    "into": "en|dentro de",
    "in": "en|dentro de",
    "in_browser": r"en (?:(?:mi|tu|el|un) )?navegador",
    "field": (
        "campo|cuadro|barra|caja|editor|area|formulario|documento|ventana|chat|terminal|buscador"
        "|celda|bloc de notas"
    ),
    "word": "(?:la palabra|las palabras|el texto|la frase|el numero|lo siguiente)",
    "no_text": (
        "(?:lo|eso|esto|mi|tu|su|algo|lo mismo)\\b.*"
        "|(?:la contrasena|el nombre|la direccion|el codigo|la fecha|la hora)\\b.*"
    ),
    "no_note": "(?:un|una|me|sobre|el|la|los|las|al?|para)\\b.*",
    "search": r"busca(?:r)?|buscame",
    "find": "encuentra",
    "web": "en (?:internet|la web|linea)",
    "search_web": r"busca(?:r)? en (?:internet|la web)",
    "here": "en (?:esta|la) (?:pagina|aplicacion|ventana|lista)|en este (?:sitio|documento)",
    "search_at": "en|con",
    "open": r"abr(?:e|ir|a)|inicia(?:r)?|ejecuta(?:r)?|lanza(?:r)?",
    "goto": r"(?:ve|ir|vaya|navega|navegar|entra|entrar) (?:a|al|en)|visita(?:r)?",
    "switch": r"cambia(?:r)? a(?:l)?|pasa(?:r)? a(?:l)?",
    "front": "al frente|al primer plano",
    "bring": "trae|traer",
    "mode": r"modo(?: \w+){1,2}|tema(?: \w+){1,2}",
    "tab": "pestana|pagina|vista|seccion",
    "close": r"cierra|cerrar|cierre|sal(?:ir)? de",
    "minimize": r"minimiza(?:r)?",
    "window": "ventana(?: actual| activa)?",
    "window_of": "ventana (?:de )?",
    "popup": "menu|dialogo|cuadro de dialogo|ventana emergente|menu contextual",
    "app": "aplicacion|app|programa",
    "scroll_down": (
        r"(?:desplazate|desplazar(?:se)?|desliza(?:te)?|haz scroll|scroll) (?:hacia |para )?abajo"
        r"|baja(?:r)?(?: (?:la pagina|en la pagina))?"
    ),
    "scroll_up": (
        r"(?:desplazate|desplazar(?:se)?|desliza(?:te)?|haz scroll|scroll) (?:hacia |para )?arriba"
        r"|sube(?: (?:la pagina|en la pagina))?"
    ),
    "scroll_left": r"(?:desplazate|desliza(?:te)?) (?:hacia |a )?la izquierda",
    "scroll_right": r"(?:desplazate|desliza(?:te)?) (?:hacia |a )?la derecha",
    "scroll_bottom": (
        r"(?:desplazate|baja|bajar|ve|ir|desliza(?:te)?)(?: hacia abajo)? (?:hasta |al )"
        r"(?:el )?(?:final|fondo|abajo del todo)(?: de la (?:pagina|lista))?"
    ),
    "scroll_top": (
        r"(?:desplazate|sube|subir|ve|ir|desliza(?:te)?)(?: hacia arriba)? (?:hasta |al )"
        r"(?:el )?(?:principio|inicio|comienzo|arriba del todo)(?: de la (?:pagina|lista))?"
    ),
    "scroll_to": r"(?:desplazate|baja|sube)(?: hacia (?:abajo|arriba))? hasta",
    "scroll_in": "en",
    "some": "un poco(?: mas)?|mas",
    "many": "mucho",
    "times": "veces|vez",
    "pages": "paginas?|pantallas?",
    "wait": r"espera(?:r)?",
    "moment": (
        r"espera(?:r)?(?: un (?:momento|poco|rato))?|espera(?:r)? a que (?:cargue"
        r"|se cargue) la pagina"
    ),
    "second": "segundos?|seg",
    "minute": "minutos?",
    "where": r"donde (?:esta|estan|encuentro|se encuentra)|senala(?:r|me)?",
    "where_end": "en (?:la|mi) pantalla",
    "show_where": r"(?:muestrame|ensename|dime) donde",
    "is": "esta|estan",
    "show": r"muestrame|ensename|encuentra",
    "where_do": (
        r"(?:(?:muestrame|ensename|dime) )?donde (?:puedo|se puede|debo)"
        r" (?:cambiar|encontrar|ver|abrir|activar|desactivar|ajustar)"
    ),
    "once": "una vez",
    "twice": "dos veces",
    "of": "de|del|en",
    "for": "de|del|para|junto a|llamada",
    "not": "no|nunca",
    "no_name": "con|de|por|para|como|o|sin",
    "scroll": r"desplaza(?:r|te)?|desliza(?:te)?|haz scroll|scroll|mueve",
    "down": "(?:hacia |para )?abajo",
    "up": "(?:hacia |para )?arriba",
}

FRENCH = {
    "the": "le |la |les |l'|un |une |des |du |de la |de l'|au |aux |ce |cet |cette ",
    "please": (
        r"s'?il (?:te|vous) plait|maintenant|ok|salut|bonjour|localdive"
        r"|(?:peux|pourrais)[- ]tu|(?:pouvez|pourriez)[- ]vous|tu (?:peux|pourrais)"
        r"|vous (?:pouvez|pourriez)|je (?:veux|voudrais|souhaite)(?: que tu)?|il faut|merci de"
    ),
    "thanks": "s'?il (?:te|vous) plait|stp|svp|merci",
    "then": "(?:et )?(?:puis|ensuite|apres(?: cela| ca)?|enfin|finalement)",
    "and": "et|&",
    "at": "sur|a|dans|vers",
    "pronoun": _ROMANCE_PRONOUNS,
    "vague": _ROMANCE_MINE,
    "in_it": "(?:la-)?dedans|dans (?:lui|elle|ca|cela)|a l'interieur",
    "by_it": "a cote|dessous|dessus|derriere",
    "over_there": "ici|la|la-bas",
    "unsure": "si|sauf|sans|au lieu de|mais|parce que|chaque|jusqu'a ce que",
    "copy": r"copi(?:e|er|ez)(?: (?:ca|cela|le texte|la selection))?",
    "paste": r"coll(?:e|er|ez)(?: (?:ca|cela|ici|le texte))?",
    "cut": r"coup(?:e|er|ez)(?: (?:ca|cela|le texte|la selection))?",
    "undo": r"annul(?:e|er|ez) (?:ca|cela|la derniere (?:action|modification))",
    "redo": r"retabli(?:s|r|ssez)(?: (?:ca|cela))?",
    "save": (
        r"(?:enregistr|sauvegard)(?:e|er|ez)"
        r"(?: (?:ca|cela|le (?:fichier|document)|les modifications))?"
    ),
    "select_all": r"(?:selectionn(?:e|er|ez) tout|tout selectionner)(?: le texte)?",
    "new_tab": r"(?:ouvr(?:e|ir|ez) )?(?:un )?nouvel onglet",
    "close_tab": r"ferm(?:e|er|ez) (?:l'|cet )onglet",
    "reload": r"(?:actualis|recharg|rafraichi)(?:e|er|ez|s|r|ssez) la page",
    "back": (
        r"retour(?: en arriere)?|(?:reviens|revenir|revenez|retourne|retourner|retournez|va)"
        r" en arriere|(?:reviens|revenir|retourne|retourner) a la page precedente"
    ),
    "forward": r"(?:va|aller|avance|avancer)(?: (?:en avant|d'une page))",
    "click": (
        r"cliqu(?:e|er|ez)(?: (?:sur|dans))?|(?:fais|faire|faites) un clic (?:sur|dans)"
        r"|touch(?:e|er|ez)"
    ),
    "double": (
        r"double[- ]?cliqu(?:e|er|ez)(?: sur)?"
        r"|(?:fais |faire |faites )?(?:un )?double[- ]clic sur"
    ),
    "right": (
        r"(?:(?:fais|faire|faites) )?(?:un )?clic droit sur"
        r"|cliqu(?:e|er|ez) (?:avec le bouton droit|droit) sur"
    ),
    "pick": r"selectionn(?:e|er|ez)|choisi(?:s|r|ssez)",
    "from": "dans|de|parmi",
    "drag": r"(?:fais|faire|faites) glisser|gliss(?:e|er|ez)",
    "shift": r"deplac(?:e|er|ez)",
    "folder": "dossier|corbeille",
    "onto": "vers|sur|dans|jusqu'a|a",
    "press": r"appu(?:ie|yer|yez)|press(?:e|er|ez)",
    "press_at": "sur ",
    "key": "touches?|raccourci",
    "turn_on": r"activ(?:e|er|ez)|allum(?:e|er|ez)",
    "turn_off": r"desactiv(?:e|er|ez)|etein(?:s|dre|dez)",
    "turn": "mets|mettre|mettez",
    "on": "en marche",
    "off": "a l'arret",
    "flip": r"bascul(?:e|er|ez)",
    "check": r"coch(?:e|er|ez)",
    "tick": r"coch(?:e|er|ez)",
    "uncheck": r"decoch(?:e|er|ez)",
    "box": "case|option",
    "set": r"mets|mettre|mettez|regl(?:e|er|ez)|chang(?:e|er|ez)|definis|definir",
    "to": "a|sur|en|au",
    "move": (
        r"mets|mettre|mettez|regl(?:e|er|ez)|mont(?:e|er|ez)|baiss(?:e|er|ez)|augment(?:e|er|ez)"
    ),
    "fill": r"rempli(?:s|r|ssez)",
    "with": "avec|par",
    "replace": r"remplac(?:e|er|ez) (?:le texte|le contenu) (?:dans|de|du)",
    "clear": r"vid(?:e|er|ez)|effac(?:e|er|ez) le texte (?:dans|de|du)",
    "type": r"tap(?:e|er|ez)|saisi(?:s|r|ssez)",
    "note": r"ecri(?:s|re|vez)",
    "enter": r"entr(?:e|er|ez)|inser(?:e|er|ez)",
    "into": "dans|en",
    "in": "dans|sur",
    "in_browser": r"dans (?:(?:mon|ton|le|un) )?navigateur",
    "field": (
        "champ|zone|barre|case|editeur|formulaire|document|fenetre|chat|terminal|recherche"
        "|cellule|bloc-notes"
    ),
    "word": "(?:le mot|les mots|le texte|la phrase|le nombre|ce qui suit)",
    "no_text": (
        "(?:ca|cela|mon|ma|mes|ton|ta|tes|son|sa|quelque chose|la meme chose)\\b.*"
        "|(?:le mot de passe|le nom|l'adresse|le code|la date|l'heure)\\b.*"
    ),
    "no_note": "(?:un|une|moi|sur|le|la|les|l'|au?|pour|du|des)\\b.*",
    "search": r"(?:re)?cherch(?:e|er|ez)",
    "find": r"trouv(?:e|er|ez)",
    "web": "sur (?:internet|le web)|en ligne",
    "search_web": r"(?:re)?cherch(?:e|er|ez) sur (?:internet|le web)",
    "here": (
        "(?:sur|dans) (?:cette|la) (?:page|application|fenetre|liste)|(?:sur|dans) ce (?:site"
        "|document)"
    ),
    "search_at": "sur|dans|avec",
    "open": r"ouvr(?:e|ir|ez)|lanc(?:e|er|ez)|demarr(?:e|er|ez)",
    "goto": r"(?:va|aller|allez|rends-toi|navigue) (?:sur|a|au|aux|dans|vers)|visit(?:e|er|ez)",
    "switch": r"pass(?:e|er|ez) (?:a|au|sur)|bascul(?:e|er|ez) (?:vers|sur)",
    "front": "au premier plan",
    "bring": r"mets|mettre|mettez|ramen(?:e|er|ez)",
    "mode": r"mode(?: \w+){1,2}|theme(?: \w+){1,2}",
    "tab": "onglet|page|vue|section",
    "close": r"ferm(?:e|er|ez)|quitt(?:e|er|ez)",
    "minimize": r"minimis(?:e|er|ez)|redui(?:s|re|sez)",
    "window": "fenetre(?: active| actuelle)?",
    "window_of": "fenetre (?:de |d')?",
    "popup": "menu|dialogue|boite de dialogue|popup|menu contextuel",
    "app": "application|appli|app|programme|logiciel",
    "scroll_down": (
        r"(?:(?:fais|faire|faites) )?defil(?:e|er|ez)(?: la page)?(?: (?:vers le bas|en bas))?"
        r"|descend(?:s|re|ez)(?: (?:la page|dans la page))?"
    ),
    "scroll_up": (
        r"(?:(?:fais|faire|faites) )?defil(?:e|er|ez)(?: la page)? (?:vers le haut|en haut)"
        r"|remont(?:e|er|ez)(?: (?:la page|dans la page))?"
    ),
    "scroll_left": r"(?:(?:fais|faire|faites) )?defil(?:e|er|ez) vers la gauche",
    "scroll_right": r"(?:(?:fais|faire|faites) )?defil(?:e|er|ez) vers la droite",
    "scroll_bottom": (
        r"(?:(?:(?:fais|faire) )?defil(?:e|er|ez)|descend(?:s|re|ez)|va|aller|allez)"
        r" (?:jusqu'en|(?:tout )?en|jusqu'au|au|jusqu'a la|a la) (?:bas|fin)"
        r"(?: de la (?:page|liste))?"
    ),
    "scroll_top": (
        r"(?:(?:(?:fais|faire) )?defil(?:e|er|ez)|remont(?:e|er|ez)|va|aller|allez)"
        r" (?:jusqu'en|tout en|jusqu'au|au|en) (?:haut|debut)(?: de la (?:page|liste))?"
    ),
    "scroll_to": (
        r"(?:(?:(?:fais|faire) )?defil(?:e|er|ez)|descend(?:s|re|ez)|remont(?:e|er"
        r"|ez)) jusqu'(?:a|au)"
    ),
    "scroll_in": "dans|sur",
    "some": "un peu(?: plus)?|encore",
    "many": "beaucoup",
    "times": "fois",
    "pages": "pages?|ecrans?",
    "wait": r"attend(?:s|re|ez)",
    "moment": (
        r"attend(?:s|re|ez)(?: un (?:moment|instant|peu))?|attend(?:s|re"
        r"|ez) que la page (?:se )?charge"
    ),
    "second": "secondes?|sec",
    "minute": "minutes?",
    "where": r"ou (?:est|sont|se trouve|se trouvent)|montr(?:e|er|ez) du doigt",
    "where_end": "(?:a|sur) l'ecran",
    "show_where": r"montre(?:z)?-moi ou",
    "is": "est|sont|se trouve",
    "show": r"montre(?:z)?-moi|trouv(?:e|er|ez)",
    "where_do": (
        r"(?:montre(?:z)?-moi )?ou (?:puis-je|je peux|peut-on|dois-je)"
        r" (?:changer|modifier|trouver|voir|ouvrir|activer|desactiver|regler)"
    ),
    "once": "une fois",
    "twice": "deux fois",
    "of": "de|du|dans",
    "for": "de|du|pour|a cote de",
    # "Ne pas enregistrer" is a button.
    "not": "ne|(?<!ne )pas|jamais",
    "no_name": "avec|de|par|pour|comme|ou|sans|(?:em|no|na) .+",
    "scroll": r"(?:fais|faire|faites) defiler|deplac(?:e|er|ez)",
    "down": "vers le bas",
    "up": "vers le haut",
}

ITALIAN = {
    "the": "il |lo |la |i |gli |le |l'|un |uno |una |un'|questo |questa |quel |quella ",
    "please": (
        r"per (?:favore|piacere|cortesia)|adesso|ora|ok|ehi|ciao|localdive|(?:puoi|potresti|puo)"
        r"|(?:voglio|vorrei)(?: che tu)?|devi"
    ),
    "thanks": "per (?:favore|piacere|cortesia)|grazie",
    "then": "(?:e )?(?:poi|dopo|quindi|successivamente|infine)",
    "and": "e|ed|&",
    "at": "su|sul|sulla|sullo|sull'|a|in",
    "pronoun": _ROMANCE_PRONOUNS,
    "vague": _ROMANCE_MINE,
    "in_it": "(?:la |li |qui )?dentro|in (?:esso|essa|quello|questo)|all'interno",
    "by_it": "accanto|di fianco|a fianco|sotto|sopra|dietro",
    "over_there": "qui|qua|li|la",
    "unsure": "se|tranne|eccetto|senza|invece di|ma|perche|ogni|finche|(?:da|de|ne)ll'\\w+",
    "copy": r"copia(?:re|lo)?(?: (?:questo|quello|il testo|la selezione))?",
    "paste": r"incolla(?:re|lo)?(?: (?:questo|quello|qui|il testo))?",
    "cut": r"taglia(?:re|lo)?(?: (?:questo|quello|il testo|la selezione))?",
    "undo": r"annulla(?:re)? (?:l'ultima (?:azione|modifica)|questo|quello)",
    "redo": r"(?:ripristina|ripeti)(?: (?:questo|quello|l'ultima azione))?",
    "save": r"salva(?:re|lo)?(?: (?:questo|quello|il (?:file|documento)|le modifiche))?",
    "select_all": r"seleziona(?:re)? tutto(?: il testo)?",
    "new_tab": r"(?:apr(?:i|ire) )?(?:una )?nuova scheda",
    "close_tab": r"chiud(?:i|ere) (?:la|questa) scheda",
    "reload": r"(?:ricarica|ricaricare|aggiorna|aggiornare) la pagina",
    "back": (
        r"indietro|(?:torna|tornare|vai|andare) indietro|(?:torna|tornare) alla pagina precedente"
    ),
    "forward": r"avanti|(?:vai|andare) avanti",
    "click": (
        r"clicca(?:re)?(?: (?:su|sul|sulla|sullo|sui|sulle|in))?|(?:clicca(?:re)?|(?:fai"
        r"|fare) clic)"
        r" (?:su|sul|sulla|sullo|sull')|tocca(?:re)?"
    ),
    "double": (
        r"(?:(?:fai|fare) )?doppio clic (?:su|sul|sulla|sullo|sull')"
        r"|clicca(?:re)? due volte (?:su|sul|sulla|sullo|sull')"
    ),
    "right": (
        r"(?:(?:fai|fare) )?clic (?:destro|con il (?:tasto|pulsante) destro)"
        r" (?:su|sul|sulla|sullo|sull')"
    ),
    "pick": r"seleziona(?:re)?|scegli(?:ere)?",
    "from": "da|dal|dalla|in|nel|nella",
    "drag": r"trascina(?:re)?",
    "shift": r"sposta(?:re)?",
    "folder": "cartella|cestino",
    "onto": "su|sul|sulla|sullo|in|nel|nella|a|al|alla|verso",
    "press": r"premi|premere|schiaccia(?:re)?",
    "press_at": "su ",
    "key": "tasti?|il tasto|combinazione di tasti",
    "turn_on": r"attiva(?:re)?|accend(?:i|ere)|abilita(?:re)?",
    "turn_off": r"disattiva(?:re)?|spegn(?:i|ere)|disabilita(?:re)?",
    "turn": "metti|mettere",
    "on": "acceso|attivo",
    "off": "spento|disattivo",
    "flip": "commuta|commutare",
    "check": r"spunta(?:re)?",
    "tick": r"spunta(?:re)?",
    "uncheck": r"deseleziona(?:re)?|togli la spunta (?:a|da|dalla)",
    "box": "casella|opzione",
    "set": r"imposta(?:re)?|cambia(?:re)?|regola(?:re)?|metti|mettere",
    "to": "a|su|in|al",
    "move": r"imposta(?:re)?|regola(?:re)?|metti|mettere|alza(?:re)?|abbassa(?:re)?|porta(?:re)?",
    "fill": r"riempi(?:re)?|compila(?:re)?",
    "with": "con",
    "replace": r"sostitui(?:sci|re) (?:il testo|il contenuto) (?:in|nel|nella|di|del|della)",
    "clear": r"svuota(?:re)?|cancella(?:re)? il testo (?:in|nel|nella|di|del|della)",
    "type": r"digita(?:re)?",
    "note": r"scriv(?:i|ere)",
    "enter": r"inseri(?:sci|re)|immetti|immettere",
    "into": "in|nel|nella|nello|nell'|dentro",
    "in": "in|nel|nella|nello|nell'|sul|sulla",
    "in_browser": r"nel (?:(?:mio|tuo) )?browser|in un browser",
    "field": (
        "campo|casella|barra|editor|area|modulo|documento|finestra|chat|terminale|ricerca|cella"
        "|blocco note"
    ),
    "word": "(?:la parola|le parole|il testo|la frase|il numero|quanto segue)",
    "no_text": (
        "(?:lo|questo|quello|il mio|la mia|il tuo|la tua|qualcosa)\\b.*"
        "|(?:la password|il nome|l'indirizzo|il codice|la data|l'ora)\\b.*"
    ),
    "no_note": "(?:un|una|uno|mi|su|il|lo|la|i|gli|le|l'|a|per)\\b.*",
    "search": r"cerca(?:re)?",
    "find": r"trova(?:re)?",
    "web": "su (?:internet|web)|online|sul web|in rete",
    "search_web": r"cerca(?:re)? (?:su internet|sul web|online|in rete)",
    "here": "(?:in|su) (?:questa|questo) (?:pagina|sito|app|finestra|lista|documento)|nella pagina",
    "search_at": "su|in|con",
    "open": r"apr(?:i|ire)|avvia(?:re)?|lancia(?:re)?",
    "goto": (
        r"(?:vai|andare|naviga) (?:a|al|alla|allo|alle|agli|su|sul|in|nelle|nella)|visita(?:re)?"
    ),
    "switch": r"pass(?:a|are) (?:a|al|alla|su)",
    "front": "in primo piano",
    "bring": r"porta(?:re)?|metti",
    "mode": r"(?:modalita|tema)(?: \w+){1,2}",
    "tab": "scheda|pagina|vista|sezione",
    "close": r"chiud(?:i|ere)|esci da",
    "minimize": r"minimizza(?:re)?|riduci(?: a icona)?|ridurre a icona",
    "window": "finestra(?: attiva| corrente)?",
    "window_of": "finestra (?:di |del |della )?",
    "popup": "menu|dialogo|finestra di dialogo|popup|menu contestuale",
    "app": "app|applicazione|programma",
    "scroll_down": (
        r"(?:scorri|scorrere|scrolla(?:re)?)(?: la pagina)?(?: (?:verso il basso|in basso|giu"
        r"|in giu))?"
        r"|scendi(?: nella pagina)?"
    ),
    "scroll_up": (
        r"(?:scorri|scorrere|scrolla(?:re)?)(?: la pagina)? (?:verso l'alto|in alto|su|in su)"
        r"|sali(?: nella pagina)?"
    ),
    "scroll_left": r"(?:scorri|scorrere) (?:verso|a) sinistra",
    "scroll_right": r"(?:scorri|scorrere) (?:verso|a) destra",
    "scroll_bottom": (
        r"(?:scorri|scorrere|scendi|vai|andare)(?: (?:verso il basso|giu))? (?:fino )?"
        r"(?:alla fine|in fondo|al fondo)(?: (?:della|alla) (?:pagina|lista))?"
    ),
    "scroll_top": (
        r"(?:scorri|scorrere|sali|vai|andare)(?: (?:verso l'alto|su))? (?:fino )?"
        r"(?:all'inizio|in cima)(?: (?:della|alla) (?:pagina|lista))?"
    ),
    "scroll_to": r"(?:scorri|scendi|sali)(?: verso (?:il basso|l'alto))? fino (?:a|al|alla)",
    "scroll_in": "in|nel|nella",
    "some": "un po'?(?: di piu)?|ancora",
    "many": "molto",
    "times": "volte|volta",
    "pages": "pagine|pagina|schermate",
    "wait": r"aspetta(?:re)?|attend(?:i|ere)",
    "moment": (
        r"(?:aspetta(?:re)?|attend(?:i|ere))(?: un (?:momento|attimo|po'?))?"
        r"|(?:aspetta|attendi) che la pagina (?:si )?carichi"
    ),
    "second": "secondi|secondo|sec",
    "minute": "minuti|minuto",
    "where": r"dov'?e|dove (?:e|sono|si trova|si trovano)|indica(?:mi)?",
    "where_end": "sullo schermo",
    "show_where": r"mostrami dove",
    "is": "e|sono|si trova",
    "show": r"mostrami|trova(?:re)?",
    "where_do": (
        r"(?:mostrami )?dove (?:posso|si puo|devo)"
        r" (?:cambiare|modificare|trovare|vedere|aprire|attivare|disattivare|regolare)"
    ),
    "once": "una volta",
    "twice": "due volte",
    "of": "di|del|della|in|nella",
    "for": "di|del|della|per|accanto a",
    "not": "non|mai",
    "no_name": "con|di|per|come|o|senza|da",
    "scroll": "scorri|scorrere|fai scorrere",
    "down": "verso il basso|in basso|giu|in giu",
    "up": "verso l'alto|in alto|su|in su",
}

PORTUGUESE = {
    "the": "o |a |os |as |um |uma |este |esta |esse |essa |ao |aos ",
    "please": (
        r"por favor|agora|ok|oi|ola|localdive|(?:voce )?(?:pode|poderia)|(?:eu )?(?:quero|gostaria)"
        r"(?: que voce)?(?: de)?|preciso|vamos|so"
    ),
    "thanks": "por favor|obrigad[oa]",
    "then": "(?:e )?(?:depois|entao|em seguida|a seguir|por fim|finalmente)",
    "and": "e|&",
    "at": "em|no|na|nos|nas|para|sobre",
    "pronoun": _ROMANCE_PRONOUNS,
    "vague": _ROMANCE_MINE,
    "in_it": "(?:ai |ali |la )?dentro|nel[ea]|nisso|nisto",
    "by_it": "ao lado|embaixo|debaixo|em cima|atras",
    "over_there": "aqui|ali|ai|la",
    "unsure": "se|exceto|sem|em vez de|mas|porque|cada|ate que",
    "copy": r"copi(?:e|ar|a)(?: (?:isso|isto|o texto|a selecao))?",
    "paste": r"col(?:e|ar|a)(?: (?:isso|isto|aqui|o texto))?",
    "cut": r"recort(?:e|ar|a)(?: (?:isso|isto|o texto|a selecao))?",
    "undo": r"desfa(?:ca|zer|z)(?: (?:isso|isto|a ultima acao))?",
    "redo": r"refa(?:ca|zer|z)(?: (?:isso|isto))?",
    "save": (
        r"(?:salv(?:e|ar|a)|guard(?:e|ar|a))(?: (?:isso|isto|o (?:arquivo|documento)"
        r"|as alteracoes))?"
    ),
    "select_all": r"selecion(?:e|ar|a) tudo|selecion(?:e|ar|a) todo o texto",
    "new_tab": r"(?:abr(?:a|ir|e) )?(?:uma )?nova (?:aba|guia)",
    "close_tab": r"fech(?:e|ar|a) (?:a|esta|essa) (?:aba|guia)",
    "reload": r"(?:recarregu|atualiz)(?:e|ar|a) a pagina|recarrega(?:r)? a pagina",
    "back": (
        r"volt(?:e|ar|a)(?: (?:para tras|uma pagina))?|(?:volt(?:e|ar|a)|va"
        r"|vai) para a pagina anterior"
    ),
    "forward": r"avanc(?:e|ar|a)(?: uma pagina)?|(?:va|vai) para (?:a )?frente",
    "click": (
        r"cli(?:que|car|ca)(?: (?:em|no|na|nos|nas|sobre))?|toqu(?:e|ar) (?:em|no|na)"
    ),
    "double": (
        r"cli(?:que|car|ca) duas vezes (?:em|no|na)"
        r"|(?:de |dar |da )?(?:um )?(?:clique duplo|duplo clique) (?:em|no|na)"
    ),
    "right": (
        r"cli(?:que|car|ca) com o botao direito (?:em|no|na)"
        r"|(?:de |dar |da )?(?:um )?clique (?:com o botao )?direito (?:em|no|na)"
    ),
    "pick": r"selecion(?:e|ar|a)|escolh(?:a|er|e)",
    "from": "de|do|da|em|no|na",
    "drag": r"arrast(?:e|ar|a)",
    "shift": r"mov(?:a|er)",
    "folder": "pasta|lixeira",
    "onto": "para|ate|sobre|em|no|na",
    "press": r"pression(?:e|ar|a)|apert(?:e|ar|a)",
    "press_at": "em ",
    "key": "teclas?|atalho",
    "turn_on": r"ativ(?:e|ar|a)|lig(?:ue|ar|a)|habilit(?:e|ar|a)",
    "turn_off": r"desativ(?:e|ar|a)|deslig(?:ue|ar|a)|desabilit(?:e|ar|a)",
    "turn": "coloque|colocar|deixe",
    "on": "ligado|ativado",
    "off": "desligado|desativado",
    "flip": r"altern(?:e|ar|a)",
    "check": r"mar(?:que|car|ca)",
    "uncheck": r"desmar(?:que|car|ca)",
    "box": "caixa|opcao",
    "set": r"defin(?:a|ir|e)|mud(?:e|ar|a)|alter(?:e|ar|a)|ajust(?:e|ar|a)|coloque|colocar|troque",
    "to": "para|em|como",
    "move": r"aument(?:e|ar|a)|diminu(?:a|ir)|ajust(?:e|ar|a)|coloque|colocar|mov(?:a|er)",
    "fill": r"preench(?:a|er|e)",
    "with": "com|por",
    "replace": r"substitu(?:a|ir|i) o (?:texto|conteudo) (?:de|do|da|em|no|na)",
    "clear": r"limp(?:e|ar|a)|apag(?:ue|ar|a) o texto (?:de|do|da|em|no|na)",
    "type": r"digit(?:e|ar|a)",
    "note": r"escrev(?:a|er|e)",
    "enter": r"insir(?:a|e)|inserir|introduz(?:a|ir)",
    "into": "em|no|na|dentro d[eoa]",
    "in": "em|no|na",
    "in_browser": r"no (?:(?:meu|seu) )?navegador|em um navegador",
    "field": (
        "campo|caixa|barra|editor|area|formulario|documento|janela|chat|terminal|pesquisa|busca"
        "|celula|bloco de notas"
    ),
    "word": "(?:a palavra|as palavras|o texto|a frase|o numero|o seguinte)",
    "no_text": (
        "(?:isso|isto|meu|minha|seu|sua|algo|o mesmo)\\b.*"
        "|(?:a senha|o nome|o endereco|o codigo|a data|a hora)\\b.*"
    ),
    "no_note": "(?:um|uma|me|sobre|o|a|os|as|ao|para)\\b.*",
    "search": r"(?:pesquis|procur|busqu|busc)(?:e|ar|a)(?: por)?",
    "find": r"encontr(?:e|ar)",
    "web": "(?:na (?:internet|web)|online)",
    "search_web": r"(?:pesquis|procur|busqu|busc)(?:e|ar|a) na (?:internet|web) por",
    "here": (
        "(?:nesta|nessa|na) (?:pagina|janela|lista)|(?:neste|nesse) (?:site|aplicativo"
        "|documento)"
    ),
    "search_at": "no|na|em",
    "open": r"abr(?:a|ir|e)|inici(?:e|ar|a)|execut(?:e|ar|a)",
    "goto": r"(?:va|vai|ir|naveg(?:ue|ar)) (?:para|ate|a|ao)|acess(?:e|ar|a)|visit(?:e|ar|a)",
    "switch": r"(?:mud(?:e|ar|a)|troque|alter(?:ne|nar)|pass(?:e|ar)) para",
    "front": "para (?:a )?frente|em primeiro plano",
    "bring": r"trag(?:a)|traz(?:er)?",
    "mode": r"modo(?: \w+){1,2}|tema(?: \w+){1,2}",
    "tab": "aba|guia|pagina|secao",
    "close": r"fech(?:e|ar|a)|sai(?:a|r) d[eoa]",
    "minimize": r"minimiz(?:e|ar|a)",
    "window": "janela(?: atual| ativa)?",
    "window_of": "janela (?:de |do |da )?",
    "popup": "menu|dialogo|caixa de dialogo|popup|menu de contexto",
    "app": "aplicativo|app|programa|aplicacao",
    "scroll_down": (
        r"(?:rol(?:e|ar|a)|desliz(?:e|ar|a))(?: a pagina)?(?: (?:para|pra) baixo)?"
        r"|des(?:ca|cer|ce)(?: (?:a|na) pagina)?"
    ),
    "scroll_up": (
        r"(?:rol(?:e|ar|a)|desliz(?:e|ar|a))(?: a pagina)? (?:para|pra) cima"
        r"|sub(?:a|ir)(?: (?:a|na) pagina)?"
    ),
    "scroll_left": r"(?:rol|desliz)(?:e|ar|a) para a esquerda",
    "scroll_right": r"(?:rol|desliz)(?:e|ar|a) para a direita",
    "scroll_bottom": (
        r"(?:rol(?:e|ar|a)|des(?:ca|cer|ce)|va|vai)(?: para baixo)? (?:ate|para) o"
        r" (?:fim|final|fundo)(?: da (?:pagina|lista))?"
    ),
    "scroll_top": (
        r"(?:rol(?:e|ar|a)|sub(?:a|ir)|volte|va|vai)(?: para cima)? (?:ate|para|ao) (?:o )?"
        r"(?:inicio|topo|comeco)(?: da (?:pagina|lista))?"
    ),
    "scroll_to": r"(?:rol(?:e|ar|a)|des(?:ca|cer|ce)|sub(?:a|ir))(?: para (?:baixo|cima))? ate",
    "scroll_in": "em|no|na",
    "some": "um pouco(?: mais)?|mais",
    "many": "muito",
    "times": "vezes|vez",
    "pages": "paginas?|telas?",
    "wait": r"esper(?:e|ar|a)|aguard(?:e|ar|a)",
    "moment": (
        r"(?:esper(?:e|ar|a)|aguard(?:e|ar|a))(?: um (?:momento|pouco|instante))?"
        r"|(?:espere|aguarde) a pagina carregar"
    ),
    "second": "segundos?|seg",
    "minute": "minutos?",
    "where": r"onde (?:esta|estao|fica|ficam|encontro)|apont(?:e|ar) para",
    "where_end": "na tela",
    "show_where": r"(?:mostre-me|me mostre|mostre) onde",
    "is": "esta|estao|fica",
    "show": r"mostre-me|me mostre|encontr(?:e|ar)",
    "where_do": (
        r"(?:(?:mostre-me|me mostre|mostre) )?onde (?:posso|eu posso|devo)"
        r" (?:mudar|alterar|encontrar|ver|abrir|ativar|desativar|ajustar)"
    ),
    "once": "uma vez",
    "twice": "duas vezes",
    "of": "de|do|da|em|na|no",
    "for": "de|do|da|para|ao lado de",
    "not": "nao|nunca",
    "no_name": "com|de|por|para|como|ou|sem|sur .+",
    "scroll": r"rol(?:e|ar|a)|desliz(?:e|ar|a)",
    "down": "(?:para|pra) baixo",
    "up": "(?:para|pra) cima",
}

# Turkish puts the verb last and marks the object with endings, so it has its own sentences.
# @do is every polite or plural ending of a verb: ac, acin, acar misin, acabilir misin.
TURKISH = {
    "the": "bir |su |bu |o ",
    "please": (
        r"lutfen|rica etsem|simdi|hemen|once|ilk once|hadi|haydi|localdive|bi|bir zahmet|sadece"
        r"|(?:tamam|hey|merhaba|selam)(?=,)|bana(?=.* goster)"
    ),
    "thanks": r"lutfen|tesekkurler|tesekkur ederim|sagol|sag ol|benim icin",
    "then": (
        "(?:ve )?(?:sonra|ardindan|daha sonra|ondan sonra|bundan sonra|en son(?:da)?|son olarak)"
    ),
    "and": "ve|&",
    "at": r"(?!)",
    "pronoun": (
        "bu|su|o|bunu|sunu|onu|buna|suna|ona|bunlari|onlari|burasi|buraya|oraya|surayi|burayi"
        "|bir sey|her sey|her seyi|seyi|beni|bana|ne|neyi|kim|hepsi(?:ni)?|tumu(?:nu)?"
    ),
    "in_it": "(?:onun |bunun |sunun )?(?:icine|icerisine)|oraya|buraya|suraya",
    "by_it": (
        "(?:onun |bunun |sunun )?(?:ic|alt|ust|yan|arka|on|sol|sag)(?:s?[iu])n?daki|(?:onun "
        "|bunun |sunun )?(?:icindeki|ustundeki|onundeki)"
    ),
    "over_there": "oradaki|buradaki|suradaki",
    "unsure": (
        r"eger|haric|ama|fakat|yerine|olmadan|kadar|butun|tum|her bir|degil|asla|sakin|yoksa"
        r"|dun|diger|\w+[dt][iu]g[iu](?:m|miz|n|niz)"
    ),
    "do": (
        r"(?:y?[iu]n(?:[iu]z)?|[aeiu]?r m[iu]s[iu]n(?:[iu]z)?|y?[ae]bilir misin(?:iz)?|s[ae]n[ae]"
        r"|y?[ae]l[iu]m|m[ae]n(?:iz)?i? ist(?:iyorum|erim)|m[ae]k ist(?:iyorum|erim))?"
    ),
    "copy": r"(?:(?:bunu|sunu|onu|metni|secimi|secili metni) )?kopyala@do",
    "paste": r"(?:(?:bunu|sunu|onu|metni|buraya) )?yapistir@do",
    "cut": r"(?:(?:bunu|sunu|onu|metni|secimi) )?kes@do",
    "undo": r"(?:(?:bunu|son islemi|son degisikligi) )?geri al@do",
    "redo": r"yinele@do|ileri al@do",
    "save": r"(?:(?:bunu|dosyayi|belgeyi|degisiklikleri|sayfayi) )?kayde[td]@do",
    "select_all": r"(?:tumunu|hepsini|her seyi|butun metni|tum metni|metnin tamamini) sec@do",
    "new_tab": r"yeni (?:bir )?sekme(?:yi)? ac@do|yeni sekme",
    "close_tab": r"(?:bu |acik )?sekmeyi kapat@do",
    "reload": r"sayfayi yenile@do",
    "back": (
        r"geri(?: (?:gi[td]|don|gel)@do)?|(?:bir )?(?:onceki|bir onceki) (?:sayfaya|ekrana)"
        r" (?:gi[td]|don)@do|bir geri gi[td]@do"
    ),
    "forward": r"ileri(?: gi[td]@do)?|(?:bir )?sonraki sayfaya gi[td]@do",
    "click": r"tikla@do",
    "press": r"bas@do",
    "key": r"tus(?:una|larina|u)|tus(?:un)?a",
    "double": r"(?:cift|iki (?:kez|kere|defa)) tikla@do",
    "right": r"sag(?:la| tus(?:la)?| tiklama)? tikla@do",
    "pick": r"sec@do",
    "drag": r"surukle(?:yip birak)?@do|tasi@do",
    "over": r"(?:n?[iu]n )?(?:ustune|uzerine|icine)",
    "enable": (
        r"(?:etkinlestir|aktiflestir|aktif e[td]|etkin hale getir|aktif hale getir|acik hale getir"
        r"|acik yap|isaretle)@do"
    ),
    "disable": (
        r"(?:devre disi birak|pasif e[td]|pasiflestir|etkisizlestir|devre disi hale getir"
        r"|kapali yap|pasif hale getir)@do"
    ),
    "unmark": r"isaretini kaldir@do",
    "ac": r"ac@do",
    "kapat": r"kapat@do",
    "toggles": (
        r".*(?:\bmod(?:u|unu)?|\btema(?:yi|si|sini)?|bluetooth\S*|wi-?fi\S*|kablosuz(?: ag)?\S*"
        r"|bildirimler\S*|konum\S*|ucak modu\S*|gece isigi\S*|duzen(?:i|ini)?)"
    ),
    "flip": r"tersine cevir@do",
    "open": r"(?:ac|baslat|calistir)@do",
    "goto": r"(?:gi[td]|gir)@do",
    "switch": r"(?:gec|gecis yap)@do",
    "front": r"(?:one|on plana) getir@do",
    "close": r"(?:kapat|sonlandir)@do",
    "quit": r"cik@do",
    "minimize": r"(?:kucult|simge durumuna (?:kucult|getir)|asagi al)@do",
    "window": r"(?:bu |acik |aktif |on(?:deki)? )?pencere(?:yi)?",
    "popup": r"(?:menu|iletisim kutusu|acilir pencere|diyalog)\w*",
    "to_window": r"penceresine|uygulamasina|programina",
    "to_tab": r"sekmesine|sayfasina|sekmeye|sayfaya|bolumune|gorunumune",
    "type": r"yaz@do",
    "enter": r"gir@do",
    "field": (
        r"(?:alan|kutu|kutucug|cubug|bolum|kism|satir|hucre|editor|duzenleyici|defter|belge|pencere"
        r"|form|not|sohbet|terminal|konsol|uygulama|arama)(?:s?[iu]n[ae]|[yn]?[ae]|lari?n?[ae]?)"
    ),
    "word": r"(?:sunu|bunu|su (?:metni|kelimeyi))",
    "no_text": (
        r"(?:bunu|sunu|onu|bir seyi?|adimi|adini|ismimi|ismini|sifremi|sifreyi|sifreni|adresimi"
        r"|adresi|tarihi|saati|kodu)(?: .*)?|(?:bana|ona) .*|(?:bir )?(?:mail|e-?posta|mesaj|not"
        r"|siir|mektup|yazi|kod|program)"
    ),
    "set": (
        r"(?:yap|(?:olarak|diye) (?:ayarla|degistir|sec|belirle)|ile degistir|ayarla|getir)@do"
    ),
    "level": r"(?:yap|getir|ayarla|cikar|indir|yukselt|dusur|cek)@do",
    "clear": r"(?:temizle|bosalt)@do",
    "search": r"(?:icin )?ar(?:a|at)@do",
    "web": r"internette|web'?de|nette",
    "site": r"(?P<site>[\w.]+)'?[dt][ae]",
    "app": "uygulamasi|programi|uygulama|program",
    "scroll": r"(?:kaydir|scroll yap|scrolla)@do",
    "down": r"(?:asagi(?:ya)?|asagi dogru)",
    "up": r"(?:yukari(?:ya)?|yukari dogru)",
    "left": r"sola(?: dogru)?",
    "right_to": r"saga(?: dogru)?",
    "go_down": r"(?:kaydir|in|gi[td])@do",
    "go_up": r"(?:kaydir|cik|gi[td]|don)@do",
    "bottom": (
        r"(?:en (?:alta|asagi(?:ya)?|sona)|(?:sayfanin|listenin|belgenin) (?:sonuna|altina"
        r"|en altina))"
    ),
    "top": (
        r"(?:en (?:uste|yukari(?:ya)?|basa)|(?:sayfanin|listenin|belgenin) (?:basina|ustune"
        r"|en ustune))"
    ),
    "some": "biraz(?: daha)?|azicik|daha",
    "many": "cok|iyice",
    "times": "kez|kere|defa",
    "pages": "sayfa|ekran",
    "wait": r"bekle@do",
    "moment": (
        r"(?:biraz |bir (?:saniye|dakika|sure) )?bekle@do"
        r"|sayfa(?:nin)? yuklen(?:mesini|ene kadar|ince) bekle@do"
    ),
    "second": "saniye|sn",
    "minute": "dakika|dk",
    "where": r"(?:nerede(?: (?:bulunuyor|duruyor))?|nerde|hani)(?: (?:goster@do))?",
    "show": r"(?:goster|isaret e[td])@do",
    "place": r"(?:n?[iu]n )?(?:yerini|nerede oldugunu)",
    "once": "bir kez",
    "twice": "iki (?:kez|kere|defa)",
    "not": "(?!)",
    "no_name": "ile|icin|gibi|veya|ya da",
    "here": "bu (?:sayfada|sitede|pencerede|uygulamada|belgede|listede)|burada|sayfada",
    "the_end": r"(?:n?[iu]n )?(?:sonuna|en altina|altina)",
    "the_top": r"(?:n?[iu]n )?(?:basina|en ustune|ustune)",
    "where_do": r"nere(?:den|de) (?:ac|degis|ayarla|bul|gor)\w*(?: m[iu]y[iu]m)?",
}

# Verb stems that can end in -ip: "Ayarlari acip Gorunum'e tikla" are two steps.
TURKISH_STEMS = (
    "ac|kapat|tikla|yaz|bas|sec|git|gid|gir|gec|don|in|cik|kopyala|yapistir|kaydet|kayded|kaydir"
    "|surukle|isaretle|bekle|kucult|etkinlestir|ara|calistir|baslat|yap|getir|birak|ayarla|kes"
    "|temizle|degistir"
)

# Japanese puts the verb last and marks roles with explicit particles (を, に, へ, で, と, は).
JAPANESE = {
    "the": "(?!)",
    "please": r"すみません(?:が)?|まず(?:は)?|最初に|今すぐ|ねえ|あの|localdive",
    "thanks": r"お願いします|ありがとう(?:ございます)?",
    "then": r"それから|次に|そのあと(?:に)?|その後(?:に)?|続いて|そして|最後に|あとで",
    "and": "と|&",
    "at": "(?!)",
    "req": r"(?:ください|下さい|くれますか|もらえますか|くれる|ほしい|ね)?",
    "suru": r"(?:し(?:て@req|ます|ろ|せよ)?|する|をお願い(?:します)?)?",
    "never": (
        r"(?:し|開か|開け|押さ|打た|書か|閉じ|消さ|戻ら|進ま)ないで|しないでください"
        r"|(?:し|開き|押し)ません|するな|やめて"
    ),
    "pronoun": (
        r"これ|それ|あれ|ここ|そこ|あそこ|こちら|そちら|あちら|私|わたし|僕|ぼく|あなた"
        r"|彼|彼女|みんな|何か|なんでも|全部|すべて|全て"
    ),
    "in_it": r"(?:そこに|ここに|その中に|中へ|中に)",
    "by_it": r"(?:(?:その|この|あの)?(?:隣|横|上|下|中|後ろ|前)の)",
    "over_there": r"(?:そこ|ここ|あそこ)に?",
    "unsure": (
        r"もし|けれど|けど|でも|しかし|または|あるいは|以外|代わり|すべて|全て|全部|どの|どれ"
        r"|どちら|何|なに|誰|だれ|どう|なぜ|いつ|昨日|さっき|最近の|最新の|私の|自分の|別の"
        r"|他の|全部の"
    ),
    "no_name": (
        r"ボタン|リンク|タブ|メニュー|チェックボックス|スイッチ|入力欄|テキストボックス"
        r"|ボックス|アイコン|ファイル|フォルダ|ウィンドウ|アプリ|項目|ページ|画面|リスト"
        r"|スライダー|ダイアログ|ポップアップ|キー"
    ),
    "no_text": (
        r"(?:これ|それ|あれ|何か|全部|すべて|全て|自分の.+|私の.+|パスワード|ユーザー名"
        r"|ユーザ名|名前|住所|日付|時間|コード|答え|結果|メッセージ|メール|件名|タイトル)"
    ),
    "no_note": r".*(?:メール|手紙|詩|小説|記事|コード|プログラム|レポート|文章)",
    "copy": r"(?:(?:これ|それ|テキスト|選択範囲)を)?コピー@suru",
    "paste": (
        r"(?:(?:これ|それ|ここに|テキスト)を?)?"
        r"(?:ペースト@suru|貼り付(?:けて@req|ける|けます|け))"
    ),
    "cut": r"(?:(?:これ|それ|選択範囲)を)?(?:カット@suru|切り取(?:って@req|る|ります|れ))",
    "undo": (
        r"(?:(?:これ|さっきの操作|直前の操作)を)?(?:元に戻(?:して@req|す|します|せ)"
        r"|アンドゥ@suru|取り消(?:して@req|す|します|せ))"
    ),
    "redo": r"やり直(?:して@req|す|します|せ)|リドゥ@suru",
    "save": r"(?:(?:これ|ファイル|ドキュメント|変更|ページ)を)?保存@suru",
    "select_all": r"(?:すべて|全て|全部|全テキスト)を?選択@suru|全選択@suru",
    "new_tab": r"新しいタブを?@open|新規タブ(?:を?@open)?",
    "close_tab": r"(?:この|現在の)?タブを@close",
    "reload": r"(?:(?:この)?ページを)?(?:再読み込み|リロード|更新)@suru",
    "go_back": r"戻(?:って@req|る|ります|れ)",
    "back": r"(?:前の(?:ページ|画面)に)?@go_back",
    "go_forward": r"進(?:んで@req|む|みます|め)",
    "forward": r"(?:次の(?:ページ|画面)に)?@go_forward",
    "click": r"(?:左)?(?:クリック|タップ)@suru",
    "double": r"ダブル(?:クリック|タップ)@suru",
    "right": r"右(?:クリック|タップ)@suru",
    "pick": r"選択@suru|選(?:んで@req|ぶ|びます|べ)",
    "press": r"押(?:して@req|す|します|せ)",
    "key": r"キー",
    "turn_on": r"(?:オン|有効)にし(?:て@req|ます)|(?:オン|有効)にする",
    "turn_off": r"(?:オフ|無効)にし(?:て@req|ます)|(?:オフ|無効)にする",
    "type": r"入力@suru|打(?:って@req|つ|ちます|て)",
    "note": r"書(?:いて@req|く|きます|け)",
    "enter": r"入力@suru",
    "put": r"入れ(?:て@req|る|ます|ろ)",
    "field": (
        r"(?:入力欄|検索欄|テキストボックス|検索ボックス|メッセージ欄|金額欄|名前欄|欄|ボックス"
        r"|フィールド|バー|エディタ|フォーム|チャット|ターミナル|メモ帳)"
    ),
    "control": (
        r"(?:ボタン|リンク|タブ|メニュー|チェックボックス|スイッチ|入力欄|検索欄|テキストボックス"
        r"|ボックス|フィールド|アイコン|リスト|スライダー|欄)"
    ),
    "word": r"(?:文字|単語|テキスト)",
    "search": r"検索@suru|探(?:して@req|す|します|せ)",
    "web": r"(?:ネット|ウェブ|web|インターネット)",
    "here": r"(?:この|現在の)?(?:ページ|サイト|画面|ウィンドウ|リスト|ドキュメント)(?:内)?",
    "open": r"開(?:いて@req|く|きます|け(?:て@req|る|ます|ろ)?)|起動@suru",
    "goto": r"移動@suru|行(?:って@req|く|きます|け)",
    "switch": r"切り替(?:えて@req|える|えます|えろ)",
    "close": r"閉(?:じて@req|じる|じます|じろ)|終了@suru",
    "minimize": r"最小化@suru",
    "window": r"(?:この|現在の|アクティブな)?ウィンドウ",
    "popup": r"(?:メニュー|ポップアップ|ダイアログ)",
    "scroll": r"スクロール@suru",
    "scroll_move": (
        r"スクロール@suru|移動@suru|行(?:って@req|く|きます|け)|戻(?:って@req|る|ります|れ)"
    ),
    "scroll_area": r"(?:この)?(?:ページ|画面|リスト|ウィンドウ)",
    "bottom": r"一番下|最下部|最後|末尾",
    "top": r"一番上|最上部|先頭|最初",
    "some": r"少し|ちょっと|もう少し",
    "many": r"大きく|たくさん|ぐっと|ずっと",
    "wait": r"待(?:って@req|つ|ちます|て)|待機@suru",
    "moment": r"(?:少し|ちょっと|しばらく)?@wait|ページの読み込みを@wait",
    "show": r"見せ(?:て@req|る|ます|ろ)",
    "tell": r"教え(?:て@req|る|ます|ろ)",
    "point_verb": r"指し示(?:して@req|す|します|せ)|指(?:して@req|す|します|せ)|ハイライト@suru",
    "not": "(?!)",
}

# Te-form verb endings that can end a clause in a multi-step Japanese request.
JAPANESE_TE = (
    "して|開いて|開けて|押して|打って|書いて|閉じて|戻って|進んで|行って|選んで|切り替えて"
    "|待って|探して|見せて|教えて|指して|消して|入れて|貼り付けて|切り取って"
)

LANGUAGES = {
    "en": ENGLISH,
    "tr": TURKISH,
    "de": GERMAN,
    "es": SPANISH,
    "fr": FRENCH,
    "it": ITALIAN,
    "pt": PORTUGUESE,
    "ja": JAPANESE,
}

NUMBERS = {
    word: value
    for value, words in {
        1: "one a an bir ein eine einen uno una un une um uma 一",
        2: "two iki zwei dos deux due dois duas 二",
        3: "three uc drei tres trois tre 三",
        4: "four dort vier cuatro quatre quattro quatro 四",
        5: "five bes funf cinco cinq cinque 五",
        6: "six alti sechs seis sei 六",
        7: "seven yedi sieben siete sept sette sete 七",
        8: "eight sekiz acht ocho huit otto oito 八",
        9: "nine dokuz neun nueve neuf nove 九",
        10: "ten on zehn diez dix dieci dez 十",
        15: "fifteen fifteen funfzehn quince quinze quindici",
        20: "twenty yirmi zwanzig veinte vingt venti vinte",
        30: "thirty otuz dreissig dreißig treinta trente trenta trinta",
    }.items()
    for word in words.split()
}

# Names of keys in the eight languages. The values are the names that the input layer knows.
KEYS = {
    word: key
    for key, words in {
        "ctrl": "ctrl control strg steuerung kontrol コントロール",
        "shift": "shift umschalt umschalttaste mayus maiusc シフト",
        "alt": "alt option opt オルト",
        "cmd": "cmd command kommando comando commande コマンド",
        "win": "win windows super meta ウィンドウズ",
        "mod": "mod",
        "enter": (
            "enter return eingabe eingabetaste entertaste intro entree invio giris"
            " エンター リターン 改行"
        ),
        "esc": "esc escape echap kacis エスケープ",
        "tab": "tab tabulator tabulatortaste tabulador tabulation タブ",
        "space": (
            "space spacebar leertaste leerzeichen espacio espace spazio espaco bosluk スペース"
        ),
        "backspace": "backspace rucktaste retroceso バックスペース",
        "delete": "delete del entf entfernen suprimir supr suppr canc デリート",
        "insert": "insert ins einfg",
        "home": "home pos1 ホーム",
        "end": "end ende fin fine エンド",
        "page_up": "pageup pgup ページアップ",
        "page_down": "pagedown pgdn ページダウン",
        "up": "up arrowup uparrow 上 上矢印",
        "down": "down arrowdown downarrow 下 下矢印",
        "left": "left arrowleft leftarrow 左 左矢印",
        "right": "right arrowright rightarrow 右 右矢印",
        "caps_lock": "capslock",
        "print_screen": "printscreen prtsc",
        "+": "plus arti",
        "-": "minus eksi",
        ",": "comma virgul",
        ".": "period dot nokta punkt",
        "/": "slash",
    }.items()
    for word in words.split()
}

# Key names of more than one word, replaced before the keys are read.
LONG_KEYS = {
    r"page up|bild nach oben|page haut|ページ ?アップ": "pageup",
    r"page down|bild nach unten|page bas|ページ ?ダウン": "pagedown",
    r"caps lock": "capslock",
    r"print screen": "printscreen",
    r"space ?bar|barra espaciadora|barre d'espace|barra spaziatrice|barra de espaco"
    r"|スペース ?(?:バー|キー)": "space",
    r"retour arriere|バック ?スペース": "backspace",
    r"(?:arrow up|up arrow|pfeil (?:nach )?oben|pfeiltaste (?:nach )?oben|flecha (?:hacia )?arriba"
    r"|fleche (?:du |vers le )?haut|freccia (?:in )?su|seta para cima|yukari ok"
    r"|上(?:矢印|カーソル)(?:キー)?)": "up",
    r"(?:arrow down|down arrow|pfeil (?:nach )?unten|pfeiltaste (?:nach )?unten"
    r"|flecha (?:hacia )?abajo|fleche (?:du |vers le )?bas|freccia (?:in )?giu|seta para baixo"
    r"|asagi ok|下(?:矢印|カーソル)(?:キー)?)": "down",
    r"(?:arrow left|left arrow|pfeil (?:nach )?links|flecha izquierda|fleche gauche"
    r"|freccia (?:a )?sinistra|seta para a esquerda|sol ok|左(?:矢印|カーソル)(?:キー)?)": "left",
    r"(?:arrow right|right arrow|pfeil (?:nach )?rechts|flecha derecha|fleche droite"
    r"|freccia (?:a )?destra|seta para a direita|sag ok|右(?:矢印|カーソル)(?:キー)?)": "right",
}

MODIFIERS = {"ctrl", "shift", "alt", "cmd", "win", "mod"}

SITES = {
    "google": "https://www.google.com/search?q={}",
    "youtube": "https://www.youtube.com/results?search_query={}",
    "wikipedia": "https://www.wikipedia.org/search-redirect.php?search={}",
    "github": "https://github.com/search?q={}",
    "duckduckgo": "https://duckduckgo.com/?q={}",
    "bing": "https://www.bing.com/search?q={}",
    "amazon": "https://www.amazon.com/s?k={}",
}
# No consent page in front of the results, and no account.
WEB_SEARCH = "https://duckduckgo.com/?q={}"
