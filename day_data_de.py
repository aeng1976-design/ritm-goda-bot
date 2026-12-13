# АВТОМАТИЧЕСКИ СОБРАНО из day_data.py, не редактировать вручную
# -*- coding: utf-8 -*-
"""Тексты для «Мой день»: аффирмации, советы, энергии (те же, что в плане «Баланс в ритме»).
A: аффирмации по числам 1–22 (по 3 на число). TIP: короткий совет дня по числу.
ARK: арканы 1–22 кратко. ME: энергии месяцев 1–9. SH: краткие темы 1–9.
EG: уровни графика энергии 0–9. DPLUS/DMINUS: Луна и Солнце, плюс и минус.
SUN/MOON: особые значения Солнца и Луны. YARC: арканы года подробно."""
A={1: ["Ich nutze meine Kraft für das, was mir wirklich wichtig ist.", "Ich erkenne die Chancen, die heute für mich da sind.", "Ich gestalte mein Leben selbst, Schritt für Schritt."],
 2: ["Meine innere Stimme weiß oft mehr, als ich denke.", "Ich nehme mir Zeit, in mich hineinzuhören.", "Ich vertraue meinem Bauchgefühl."],
 3: ["Ich darf genießen, was das Leben mir schenkt.", "Ich bin es wert, geliebt zu werden und Schönes zu erleben.", "Ich gestalte meinen Tag mit Freude und Leichtigkeit."],
 4: ["Ich treffe meine Entscheidungen klar und ruhig.", "Ich bringe Ordnung in mein Leben, in meinem Tempo.", "Ich übernehme Verantwortung, und das macht mich stark."],
 5: ["Ich lerne gern dazu und gebe weiter, was ich weiß.", "Ich bin offen für neues Wissen.", "Mein Weg hat einen Sinn, auch wenn ich ihn nicht immer gleich sehe."],
 6: ["Ich wähle das, was sich für mich richtig anfühlt.", "Ich entscheide mich für das, was mir guttut.", "Ich gebe Liebe und lasse Liebe zu."],
 7: ["Ich gehe meinen Weg, auch wenn er nicht immer leicht ist.", "Ich weiß, wohin ich will, und gehe los.", "Mit jedem Schritt komme ich meinem Ziel näher."],
 8: ["Ich bin ehrlich zu mir und zu anderen.", "Was ich mit gutem Gewissen tue, trägt gute Früchte.", "Ich halte, was ich verspreche."],
 9: ["Zeit für mich gibt mir Kraft und einen klaren Kopf.", "In der Ruhe finde ich meine Antworten.", "Ich vertraue meiner Erfahrung."],
 10: ["Veränderungen dürfen mir neue Türen öffnen.", "Ich bin offen für das, was sich gerade wandelt.", "Ich nehme das Leben, wie es kommt, und mache das Beste daraus."],
 11: ["Ich bin stärker, als ich manchmal glaube.", "Meine Kraft liegt in Ruhe und Gelassenheit.", "Ich gehe gut mit meiner Energie um."],
 12: ["Eine Pause ist kein Stillstand, sondern Kraft tanken.", "Ich muss nicht alles kontrollieren.", "Ich darf die Dinge auch einmal anders sehen."],
 13: ["Ich lasse Altes los und mache Platz für Neues.", "Jedes Ende ist auch ein Anfang.", "Was gehen will, darf gehen."],
 14: ["Ich finde mein gesundes Maß.", "Ich achte auf Geben und Nehmen.", "Ich bleibe in meiner Mitte."],
 15: ["Ich erkenne, was mich festhält, und entscheide mich frei.", "Ich lasse mich nicht treiben, ich entscheide selbst.", "Ich bin mehr als meine Ängste."],
 16: ["Jede Herausforderung macht mich ein Stück stärker.", "Ich baue Neues, wo Altes nicht mehr trägt.", "Wenn etwas zu Ende geht, werde ich frei für Neues."],
 17: ["Ich erlaube mir zu träumen.", "Ich glaube an meine Begabungen.", "Ich weiß, wohin ich will, und das gibt mir Hoffnung."],
 18: ["Auch nach einem trüben Tag kommt wieder Licht.", "Meine Ängste dürfen da sein, aber sie entscheiden nicht für mich.", "Ich höre auf mein Gefühl und prüfe die Fakten."],
 19: ["Ich darf strahlen und mich freuen.", "Freude ist ansteckend, und ich teile sie gern.", "Heute lasse ich die Sonne in mein Herz."],
 20: ["Ich folge dem, was wirklich zu mir gehört.", "Ich darf neu anfangen, jeden Tag.", "Ich verstehe mich selbst jeden Tag ein bisschen besser."],
 21: ["Ich bin Teil von etwas Größerem.", "Ich schließe ab, was fertig ist, und schaue nach vorn.", "Ich teile gern, was ich erreicht habe."],
 22: ["Ich bin offen für Neues und Unerwartetes.", "Ich vertraue meinem Weg, auch wenn ich nicht jede Kurve kenne.", "Ich darf das Leben leichter nehmen."]}
TIP={1: "Schreiben Sie eine neue Idee auf, die Ihnen heute kommt.",
 2: "Schicken Sie Ihrer Mutter, Schwester oder einer Freundin ein paar liebe Worte.",
 3: "Machen Sie sich selbst eine kleine Freude.",
 4: "Wenn alles zu viel wird: 2 Minuten ruhig atmen und loslassen.",
 5: "Lesen Sie 5 Seiten in einem Buch, auf das Sie schon lange Lust haben.",
 6: "Verlangen Sie heute nicht mehr von sich, als die Kraft hergibt, und gehen Sie früher schlafen.",
 7: "Wenn Unruhe aufkommt: 2 Minuten Stille oder eine kurze Meditation.",
 8: "Halten Sie sich aus fremden Streitigkeiten heraus und gönnen Sie sich einen Abend mit Ihren Liebsten.",
 9: "Nehmen Sie sich 10 Minuten für sich allein, ohne Handy.",
 10: "Lieber gut gemacht als perfekt. Und schreiben Sie einen Wunsch auf.",
 11: "2 Minuten tanzen oder kräftig auftreten: Das löst Spannung.",
 12: "Sagen Sie heute einmal Nein, wenn Ihnen die Kraft fehlt.",
 13: "Schreiben Sie einen sorgenvollen Gedanken auf einen Zettel und werfen Sie ihn weg.",
 14: "Eine warme Dusche oder ein Bad, und alles ganz in Ruhe.",
 15: "Heute keine unnötigen Einkäufe und weniger Süßes.",
 16: "10 Minuten spazieren gehen oder sich dehnen.",
 17: "Ein Spaziergang vor dem Schlafen oder Ihr Lieblingsfilm.",
 18: "Lassen Sie eine kleine Kränkung los.",
 19: "Rufen Sie Ihre Eltern an, und übertreiben Sie es heute nicht mit der Arbeit.",
 20: "Sagen Sie in Gedanken „Danke“ an die Menschen, von denen Sie abstammen.",
 21: "Lassen Sie sich heute auf keinen Streit ein.",
 22: "Tun Sie heute etwas nur aus Freude, ganz ohne Zweck."}
ARK={1:"Der Magier: Wille, Anfang",2:"Die Hohepriesterin: Intuition",3:"Die Herrscherin: Fülle",4:"Der Herrscher: Struktur",5:"Der Hierophant: Wissen, Lehrer",6:"Die Liebenden: Wahl, Liebe",
7:"Der Wagen: Ziel, Bewegung",8:"Die Gerechtigkeit: Ordnung, Ehrlichkeit",9:"Der Eremit: Rückzug, Weisheit",10:"Das Rad des Schicksals: Wandel, Glück",11:"Die Kraft: Energie, Mut",
12:"Der Gehängte: Pause, neuer Blick",13:"Der Tod: Ende und Anfang",14:"Die Mäßigkeit: Balance",15:"Der Teufel: Versuchungen, Geld, Ängste",16:"Der Turm: Umbau",
17:"Der Stern: Hoffnung, Talent",18:"Der Mond: Gefühle, Ängste",19:"Die Sonne: Freude, Erfolg",20:"Das Gericht: Erwachen, Familie",21:"Die Welt: Weite, Vollendung",22:"Der Narr: Freiheit, Leichtigkeit"}
ME={1:("Zeit zum Anfangen",["Etwas Neues beginnen oder ein neues Ziel setzen","Selbst entscheiden","Mutige erste Schritte"],"Ich erlaube mir, Neues zu beginnen. Ich vertraue meinen Entscheidungen und gehe mutig die ersten Schritte zu dem Leben, das ich mir wünsche."),
2:("Zeit für Miteinander",["Herzliche Beziehungen","Zuhören, ohne mich selbst zu verlieren","Gemeinsam statt allein"],"Ich wähle Beziehungen, in denen es Respekt, Unterstützung und Gegenseitigkeit gibt. Ich kann anderen zuhören, ohne mich selbst zu verlieren."),
3:("Zeit, sich zu zeigen",["Etwas Kreatives ausprobieren","Über mich und meine Arbeit sprechen","Neue Eindrücke sammeln"],"Ich erlaube mir, lebendig, kreativ und sichtbar zu sein. Meine Stimme zählt, und meine Ideen verdienen es, umgesetzt zu werden."),
4:("Zeit für Ordnung",["Ordnung zu Hause und bei den Finanzen","Ein fester Tagesrhythmus","Gesundheit und Schlaf"],"Ich baue ein stabiles Fundament für meine Zukunft. Was ich jeden Tag tue, bringt mich meinen großen Zielen näher."),
5:("Zeit für Neues",["Etwas Neues lernen","Eine Reise oder ein neuer Ort","Offen für neue Menschen"],"Ich bin offen für neue Möglichkeiten. Ich erlaube mir, mich zu verändern, die Welt zu entdecken und meinen eigenen Weg zu wählen."),
6:("Zeit für Liebe und Fürsorge",["Zeit mit meinen Liebsten","Ein gemütliches Zuhause","Gut für mich sorgen"],"Ich verdiene Liebe, Aufmerksamkeit und Fürsorge. Ich schaffe Harmonie um mich herum und vergesse dabei meine eigenen Bedürfnisse nicht."),
7:("Zeit, auf sich zu hören",["Ruhe und Zeit für mich","Meine Ziele überprüfen","Lesen, lernen, nachdenken"],"Ich vertraue mir und meinem Gefühl. Ich erlaube mir, langsamer zu werden, Antworten zu finden und das zu wählen, was mir wirklich wichtig ist."),
8:("Zeit für große Entscheidungen",["Ein Plan für meine Finanzen","Wichtige Entscheidungen und Vereinbarungen","Zu meinem Wert stehen"],"Ich erkenne meine Kraft und meinen Wert. Ich setze mir große Ziele, treffe verantwortungsvolle Entscheidungen und schaffe Raum für mein Wachstum."),
9:("Zeit zum Abschließen und Loslassen",["Angefangenes abschließen","Aussortieren und Überflüssiges loslassen","Dankbar zurückblicken"],"Ich nehme meine Erfahrungen dankbar an. Ich erlaube mir, Altes abzuschließen, Überflüssiges loszulassen und Platz für ein neues Kapitel zu schaffen.")}
SH={1:"Anfang",2:"Miteinander",3:"Kreativität",4:"Ordnung",5:"Wandel",6:"Liebe, Fürsorge",7:"Stille",8:"Geld, Entscheidungen",9:"Abschluss"}
EG={0:("Ruhephase und Neuordnung","Eine Zeit, in der es mehr Hindernisse und weniger Kraft geben kann, und zugleich eine Zeit der Entscheidungen. Wer jetzt gut für sich sorgt und an sich arbeitet, kann aus dem Tiefpunkt den Anfang eines Aufschwungs machen: zu Erfolg, Liebe und Glück. Wichtig ist, die Kräfte gut einzuteilen, aus Erfahrungen zu lernen und sich mit Menschen zu umgeben, bei denen Sie sich wohlfühlen.","keine großen Risiken eingehen; auf die Gesundheit achten; Ruhe, Natur und Menschen, die Ihnen guttun"),
1:("Zeit für sich und ein neuer Anfang","Die innere Kraft ist vielleicht noch gering, eine gute Zeit, bei sich zu sein. Nach schwierigeren Zeiten kann es langsam wieder bergauf gehen. Mit etwas Initiative und Ausdauer kommen gute Veränderungen in Gang: ein neues Projekt, eine Weiterbildung, eine neue Arbeit.","lieber kleine tägliche Schritte als große Sprünge; sich nicht entmutigen lassen"),
2:("Langsames, stetiges Wachstum","Geduld zahlt sich jetzt aus. Eine gute Zeit für neue Bekanntschaften und Beziehungen, für Gespräche und Vereinbarungen.","sich vor zu viel Aufregung schützen und trüben Gedanken nicht zu viel Raum geben"),
3:("Veränderung und Sichtbarkeit","Ansichten und Ziele können sich ändern, neue Kontakte entstehen. Eine gute Zeit, sich zu zeigen und Pläne zu schmieden.","Pläne gründlich durchdenken und Risiken abwägen"),
4:("Stabilität und Aufbau","Stabilität, Komfort, beruflicher Aufstieg oder eine neue Einkommensquelle sind möglich. Ein Jahr, in dem sich sorgfältige Arbeit lohnt; im Aufschwung vielleicht auch ein Umzug oder eine eigene Wohnung.","auf persönliche Entwicklung und Gesundheit achten, besonders wenn die Kraft abnimmt"),
5:("Bewegung und Wandel","Eine lebendige, ereignisreiche, aber auch unbeständige Zeit: Reisen, neue Menschen, Lernen, die Suche nach sich selbst.","umsichtig bleiben und nichts überstürzen"),
6:("Harmonie und Wohlbefinden","Vertrauen, gegenseitige Unterstützung, Liebe. Die Arbeit kann Freude machen und ein stabiles Einkommen bringen.","dranbleiben und Angefangenes zu Ende bringen; Streit vermeiden"),
7:("Selbsterkenntnis und Sprung nach vorn","Der Wunsch nach innerem Wachstum, Interesse daran, sich selbst und andere zu verstehen, und an neuem Wissen. Eine gute Zeit, innezuhalten und die Richtung zu prüfen; im Aufschwung ist ein großer Sprung nach vorn möglich.","Ziele ordnen und sich etwas Abstand vom Alltagstrubel gönnen"),
8:("Hochphase","Eine der ertragreichsten Zeiten: Geschäft, Geldanlagen, Finanzen, rechtliche Fragen. Das Materielle steht im Vordergrund, deshalb kann es mit nahestehenden Menschen auch einmal knirschen.","die Zeit voll nutzen, aber nicht auf Kosten der Beziehungen; Verträge genau prüfen"),
9:("Innerer Aufschwung","Neue Menschen, Liebe, die Früchte der eigenen Arbeit genießen; Ziele lassen sich leichter erreichen, die Möglichkeiten sind groß.","die Energie auf das lenken, was wirklich wichtig ist")}
DPLUS={0:"Balance und Standfestigkeit; Zeit zum Umdenken",1:"Neue Möglichkeiten, kleine Geschenke, persönliches Wachstum; am Selbstwert arbeiten",
2:"Mehr Energie, Hilfe von Kollegen, Geld kommt herein; Freundschaft, steigende Einnahmen",3:"Glück, Kreativität, verfahrene Situationen lösen sich, Neuanfänge",
4:"Neue Bekanntschaften, gute Verträge; guter Zeitpunkt für einen Gesundheitscheck",5:"Liebe und Reisen, Lernen, mehr Ansehen, kreative Erfolge",
6:"Romantik und finanzielles Wachstum, Zeit für sich",7:"Persönliches Glück, Erfolg in allen Bereichen",8:"Einnahmen und gute Geschäfte, Wachstum, Erweiterung",
9:"Gesundheit und Karriere: richtige Entscheidungen, Gewinn",10:"Freie Bahn: Umzüge, Lernen, Reisen, Anerkennung",11:"Wichtige Ereignisse in Familie und Beruf",
12:"Neue Position, Prämien, mehr Einkommen und Ansehen",13:"Finanzielle Veränderungen, Immobilienkauf",14:"Glück auf ganzer Linie: Erfolg in allen Bereichen"}
DMINUS={1:"Kleine Verluste, Gerede: vorsichtig bei öffentlichen Auftritten, Konflikte meiden",2:"Weniger Kraft, Verletzungsgefahr: gut auf sich achten",
3:"Fehlentscheidungen sind leichter möglich: lieber mit dem Kopf als aus dem Bauch entscheiden",4:"Das Gefühl, den Halt zu verlieren: auf die Gesundheit achten, nichts riskieren",
5:"Reibung im Alltag und in Beziehungen: nichts Teures kaufen, Streit meiden",6:"Streit ums Geld: Diskussionen meiden, auf den eigenen Körper hören",
7:"Spannungen in der Familie: an Beziehungen arbeiten, nichts überstürzen",8:"Finanziell enger: Ausgaben im Blick behalten, keine großen Anschaffungen",
9:"Gerede, Misstrauen: genau hinschauen, wem Sie vertrauen",10:"Anstrengende Zeit: auf Gesundheit und Ruf achten, keine Kredite, Umzüge oder riskanten Entscheidungen"}
def dtext(d): return DPLUS[min(d,14)] if d>=0 else DMINUS[min(-d,10)]
SUN={0:"Sonne 0: Neuausrichtung, Werte überdenken, auf die Gesundheit achten",3:"Sonne 3: Ereignisse in der Familie",6:"Sonne 6: Familie, gut für Beziehungen",9:"Sonne 9: Familie, gut für Beziehungen",
15:"Sonne 15: Familie und Beziehungen",18:"Sonne 18: Familie und Beziehungen",7:"Sonne 7: Familienbande, vielleicht ein Umzug",10:"Sonne 10: Erfolg, Anerkennung, Karriere, aktiv werden",
13:"Sonne 13: Zeit für Finanzen, größere Anschaffungen, Kredite ablösen",16:"Sonne 16: Familie, neue Projekte"}
MOON={4:"Mond 4: empfindlich für die Gesundheit, auf Verletzungen achten",7:"Mond 7: Lernen durch den Partner; im Straßenverkehr vorsichtig sein",13:"Mond 13: Fehlentscheidungen sind leichter möglich, Wichtiges lieber verschieben",16:"Mond 16: Spannungen in der Familie und bei Finanzen, nichts übers Knie brechen"}
WD=["Montag","Dienstag","Mittwoch","Donnerstag","Freitag","Samstag","Sonntag"]
WDs=["Mo","Di","Mi","Do","Fr","Sa","So"]
MN=['',"Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"]
MNg=['',"Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"]
YARC={4:("Der Herrscher","Struktur, Verantwortung, Ordnung und eigene Projekte. Ein Jahr, in dem Sie Ihr Leben in die Hand nehmen: selbst entscheiden, ein System aufbauen, Ordnung in Aufgaben und Finanzen bringen.","Nicht zu hart werden und nicht alles kontrollieren wollen; als Frau diese Energie mit Kreativität, Tanz und Selbstfürsorge ausgleichen."),
5:("Der Hierophant","Wissen, Lehren, Begleiten, Tradition und Familie. Ein Jahr zum Lernen und Weitergeben: Kurse, andere anleiten, eigene Erfahrung ordnen, Zeit mit den Älteren und den Werten der Familie.","Andere nicht belehren und ihnen die eigene Meinung nicht aufdrängen; fremde Entscheidungen respektieren; Kurse zu Ende bringen."),
7:("Der Wagen","Bewegung, Ziel, Tempo, Reisen. Ein Jahr, in dem es wichtig ist zu wissen, wohin Sie wollen, und selbst loszugehen, statt zu warten. Gut für Weiterbildung, Reisen und aktive Schritte im Beruf.","Nicht hetzen und sich nicht überladen; nicht zu viele Ziele gleichzeitig; Kurs auf das Wichtigste halten."),
8:("Die Gerechtigkeit","Ehrlichkeit, Ordnung, Vereinbarungen, Geld und Recht. Ein Jahr nach dem Motto „Wie man in den Wald hineinruft, so schallt es heraus“: Vieles kommt gerecht zurück. Gut für Unterlagen, Verträge und Ordnung in den Finanzen.","Kein Geld verleihen und keins leihen; weder sich noch andere belügen; Versprechen halten; sich nicht für Gerechtigkeit einsetzen, wo es nicht Ihre Sache ist.")}
VED={5:("Veränderung und Erweiterung","Das fünfte Jahr im neunjährigen Zyklus: die Mitte des Weges, eine Zeit der Veränderung, der Freiheit, neuer Bekanntschaften und Begegnungen. Gut, um den Kreis zu erweitern, zu reisen und von echten Erfolgen zu erzählen.","Sich nicht verzetteln und Begonnenes nicht abbrechen; die Balance zwischen Neuem und Verpflichtungen halten."),
8:("Geld, Macht, Ergebnis","Das achte Jahr im neunjährigen Zyklus: ein Jahr, um Ergebnisse zu ernten, zu verdienen, Verantwortung zu übernehmen und große Entscheidungen zu treffen. Das Materielle steht im Vordergrund.","Nicht auf Kosten von Beziehungen und Gesundheit; Ehrlichkeit in Geldfragen; nicht mit fremdem Geld riskieren.")}
YARC[9]=("Der Eremit","Weisheit, Tiefe, Rückzug und Bilanz. Ein Jahr, in dem es guttut innezuhalten, auf sich zu hören, die eigene Erfahrung zu ordnen und zu überlegen, was Sie mit anderen teilen möchten. Gut für Lernen, konzentrierte Arbeit, ruhige Übungen und das Begleiten anderer.","Sich nicht abschotten und nicht vor Menschen verstecken; aus freien Stücken helfen, nicht als Retterin; nach der Stille wieder auf andere zugehen.")
VED[9]=("Abschluss des Zyklus","Das neunte und letzte Jahr im neunjährigen Zyklus: Zeit, Bilanz zu ziehen, Begonnenes abzuschließen und Überflüssiges loszulassen: Aufgaben, Dinge, Beziehungen, die sich überlebt haben. Gut, um zu helfen, Erfahrung zu teilen und den Boden für einen Neustart 2028 vorzubereiten.","Nichts Neues mit großem Aufwand beginnen und nicht am Alten festhalten; abschließen statt abbrechen; Kraft für den neuen Zyklus sparen.")

# ---- Дополнение 03.11.2026: тексты для остальных арканов года и личных лет.
# ЧЕРНОВИК на основе кратких значений ARK/ME. Сверить с учебником перед отправкой клиенту.
_YARC_ADD={
1:("Der Magier","Wille, Anfang und eigene Initiative. Ein Jahr, in dem vieles davon abhängt, ob Sie den ersten Schritt wagen: neue Projekte, Weiterbildung, sich zeigen.","Nicht zu viel auf einmal beginnen; Angefangenes bis zum ersten Ergebnis bringen."),
2:("Die Hohepriesterin","Intuition, inneres Wissen, Stille. Ein Jahr, in dem Antworten eher von innen kommen: gut zum Lernen, Beobachten und für die Arbeit mit Wissen.","Sich nicht verschließen und nicht alles mit sich allein ausmachen; Bauchgefühle im Alltag überprüfen."),
3:("Die Herrscherin","Fülle, Weiblichkeit, Kreativität und Fürsorge. Ein Jahr des Wachsens und der schönen Dinge: gut für Familie, Zuhause, kreative Projekte und Geld durch das, was Freude macht.","Nicht ins Zuviel und in Ausgaben abrutschen; für andere sorgen, ohne sich selbst zu vergessen."),
6:("Die Liebenden","Wahl, Liebe und Beziehungen. Ein Jahr, in dem Sie mit dem Herzen wählen dürfen, aber bewusst: Beziehungen, Partnerschaft, Entweder-oder-Entscheidungen.","Entscheidungen nicht aufschieben und nicht anderen überlassen; sich nicht für Anerkennung aufopfern."),
10:("Das Rad des Schicksals","Wandel, Glück, neue Wendungen. Ein Jahr voller Bewegung und Möglichkeiten, in dem sich manches beschleunigen und von selbst verändern kann.","Nicht am Alten festhalten; Chancen ergreifen, sich aber nicht nur auf Glück verlassen."),
11:("Die Kraft","Energie, Mut, innere Stärke. Ein Jahr, in dem die Kraft für große Aufgaben reichen kann, wenn Sie sie ruhig und mit Herz einsetzen.","Keinen Druck machen und sich nicht verausgaben; den Körper schonen, Stärke mit Sanftheit verbinden."),
12:("Der Gehängte","Pause, neuer Blickwinkel, Dasein für andere. Ein Jahr, in dem die Dinge langsamer laufen können, damit Sie das Leben aus einer anderen Perspektive sehen und alte Ansichten loslassen.","Nichts erzwingen und sich nicht aufopfern; die Pause zum Nachdenken nutzen."),
13:("Der Tod","Ende des einen, Anfang des anderen. Ein Jahr tiefer Veränderungen: Manches darf gehen und macht Platz für Neues.","Nicht an Vergangenem festhalten; auf die Gesundheit achten, Gewohnheiten erneuern."),
14:("Die Mäßigkeit","Balance, Ruhe, Harmonie. Ein Jahr, in dem das rechte Maß zählt: bei Arbeit, Erholung, Gefühlen und Ausgaben.","Keine Extreme; auf Gesundheit, Rhythmus und Schlaf achten."),
15:("Der Teufel","Geld, Versuchungen, Ängste und Einfluss. Ein Jahr großer Möglichkeiten im Materiellen und zugleich ein Test, wovon man abhängig ist.","Versuchungen und Manipulation nicht nachgeben; den eigenen Ängsten ehrlich ins Auge sehen; keine Abenteuer mit Geld."),
16:("Der Turm","Umbau, Erneuerung der Grundlagen. Ein Jahr, in dem wegbrechen kann, was auf wackligem Fundament stand, damit etwas Stabileres entsteht.","Sich nicht gegen Veränderungen stemmen, die schon begonnen haben; keine riskanten Investitionen; gut auf sich aufpassen, auch körperlich."),
17:("Der Stern","Hoffnung, Talent, Anerkennung. Ein Jahr, in dem Sie Ihre Begabungen zeigen, träumen und sich anderen zeigen dürfen.","Nicht nur träumen, sondern Träume in konkrete Schritte verwandeln."),
18:("Der Mond","Gefühle, Intuition, Ängste. Ein Jahr der Emotionen und inneren Entdeckungen, in dem vieles verborgen ist und Selbstvertrauen wichtig wird.","Ängsten und Illusionen nicht nachgeben; Informationen prüfen; gut für die eigene Gefühlswelt sorgen."),
19:("Die Sonne","Freude, Erfolg, Anerkennung, Wärme. Ein Jahr, um sich zu zeigen, die eigenen Talente sichtbar zu machen und andere zu begeistern. Gut für Projekte, Familie und Freundschaften.","Nicht ausbrennen und nicht ständig im Mittelpunkt stehen wollen; Freude teilen, statt etwas zu beweisen."),
20:("Das Gericht","Erwachen, Familie, eine neue Stufe. Ein Jahr, in dem Sie herausfinden, was wirklich zu Ihnen gehört, und sich mit Familienthemen beschäftigen.","Nicht nach fremden Erwartungen leben; Frieden mit der Vergangenheit schließen, statt über sie zu urteilen."),
21:("Die Welt","Weite, Vollendung, neue Horizonte. Ein Jahr, in dem ein großer Abschnitt zu Ende geht und sich eine neue Stufe öffnet: Reisen, neue Menschen, große Pläne.","Sich nicht verzetteln; Angefangenes abschließen, bevor Neues beginnt."),
22:("Der Narr","Freiheit, Leichtigkeit, ein neuer Weg. Ein Jahr, in dem Sie neu anfangen, Neues ausprobieren und leichter leben möchten.","Nicht leichtsinnig werden; Leichtigkeit mit Achtsamkeit verbinden."),
}
for _k,_v in _YARC_ADD.items(): YARC.setdefault(_k,_v)

_VED_ADD={
1:("Anfang und neuer Zyklus","Das erste Jahr im neunjährigen Zyklus: Zeit, anzufangen, Ziele zu setzen und Entscheidungen selbst zu treffen. Was Sie jetzt beginnen, wächst in den nächsten Jahren.","Nicht auf den perfekten Moment warten; das Alte nicht mitschleppen."),
2:("Partnerschaft und Geduld","Das zweite Jahr im Zyklus: Zeit für Beziehungen, Zusammenarbeit und Geduld. Ergebnisse wachsen langsam, es ist wichtig, sich abzustimmen und zuzuhören.","Die Ereignisse nicht drängen; sich nicht im Wunsch verlieren, es allen recht zu machen."),
3:("Sichtbarkeit, Kreativität und Analyse","Das dritte Jahr im Zyklus: Zeit, sich zu zeigen, zu lernen, zu analysieren und Wissen zu teilen. Gut für Kreativität und Austausch.","Sich nicht verzetteln, nicht nur reden, sondern auch handeln; aus der Analyse Schlüsse ziehen."),
4:("Ordnung und Fundament","Das vierte Jahr im Zyklus: Zeit, ein festes Fundament zu bauen: Ordnung in Arbeit, Finanzen, Zuhause und Gesundheit.","Sich nicht mit Arbeit überlasten; Gesundheit und Schlaf schonen."),
6:("Liebe, Fürsorge und Verantwortung","Das sechste Jahr im Zyklus: Zeit für Familie, Zuhause, Liebe und Fürsorge. Gut für Beziehungen, Gemütlichkeit und die Hilfe für andere.","Sich nicht in der Sorge um andere verlieren; keine fremde Verantwortung übernehmen."),
7:("Selbsterkenntnis und Stille","Das siebte Jahr im Zyklus: Zeit, auf sich zu hören, zu lernen, zu analysieren und die Richtung zu prüfen. Ein Jahr der inneren Arbeit.","Nicht dem äußeren Ergebnis hinterherjagen; Zeit für sich und für Stille lassen."),
}
for _k,_v in _VED_ADD.items(): VED.setdefault(_k,_v)

# ===== 05.11.2026: личный год, месяц, день по материалам Александры (заменяют черновики VED) =====
VED={
1:("Die eigene Kraft entdecken","Mit diesem Jahr beginnt ein neuer Neun-Jahres-Zyklus: Sie tanken auf, bekommen frischen Schwung und Lust auf Neues. Was Sie jetzt anstoßen, kann Sie die nächsten neun Jahre begleiten. Eine gute Zeit, sich zu fragen: Wie möchte ich diese Jahre leben? Was will ich im Beruf erreichen, wie viel verdienen, wie soll mein Privatleben aussehen?","Ziele aufschreiben und den neuen Zyklus planen; Altes nicht mitschleppen."),
2:("Beziehungen, Verständnis und Balance","Ein Jahr für Zusammenarbeit und Partnerschaft: Beziehungen lassen sich verbessern, vielleicht wächst der Wunsch nach einer neuen Verbindung. Eher ein ruhiges Jahr, in dem aber auch Zweifel und Unsicherheit auftauchen können. Sie lernen sich und andere besser verstehen und dürfen dabei manches neu denken.","Beziehungen bewusst gestalten; nicht in Grübeleien versinken; sich selbst besser kennenlernen."),
3:("Beruflicher Erfolg und neues Wissen","Eines der stärksten Jahre im Zyklus: Die Kraft kann reichen, um umzusetzen, was Sie sich vor zwei Jahren vorgenommen haben. Gut für neue Kontakte, Weiterbildung, Reisen und auch Umzüge. Es heißt, Familien, die in einem solchen Jahr gegründet werden, sind besonders stabil.","Nicht darauf warten, dass sich alles von selbst fügt; weniger große Worte, mehr Taten."),
4:("Klarer Blick auf die Wirklichkeit","Ein Jahr, in dem Illusionen fallen dürfen: Vielleicht sehen Sie plötzlich klar, was Ihnen in Beziehungen, bei den Finanzen, im Beruf oder bei der Gesundheit bisher entgangen ist. Gleichzeitig ein Jahr, in dem Sie viel schaffen und Neues aufbauen können.","Sich persönliche Ziele setzen, sie von Hand aufschreiben und regelmäßig ansehen. Ohne Ziele kann das Jahr mehr Veränderungen bringen, als Ihnen lieb ist."),
5:("Austausch und neue Möglichkeiten","Die Mitte des Zyklus: Jetzt können Sie über Gespräche und neue Vereinbarungen mehr bewegen. Neue Möglichkeiten können sich auftun, und es lohnt sich, sie zu nutzen. Ein ideales Jahr, um das eigene Projekt bekannter zu machen, gemeinsam mit anderen etwas aufzubauen und fehlendes Wissen nachzuholen.","Nicht kühl oder berechnend werden; die Partnerschaft pflegen und Ärger nicht in sich hineinfressen."),
6:("Liebe, Genuss und Erfolg","Ein Jahr der Liebe, der Romantik und auch mancher Versuchung. Viele Wünsche können leichter in Erfüllung gehen, wenn Sie in Richtung Ihrer Ziele gehen. Wer schon in einer Beziehung ist, erlebt vielleicht, wie belastbar sie ist.","Der Bequemlichkeit und dem Zuviel an Genuss nicht nachgeben; dranbleiben, dann kann das Jahr Sie reich beschenken."),
7:("Inneres Wachstum und Wandel","Ein eher langsames Jahr voller Fragen: Praktische Dinge und Geld fallen vielleicht schwerer als sonst. Alte Kränkungen können hochkommen, manches lässt sich nicht leicht erklären. Dafür ein gutes Jahr für innere Entwicklung, ruhige Übungen und Kreativität. Mit etwas Disziplin für Kopf und Körper ist ein echter Durchbruch möglich.","Mehr Struktur, Bewegung und ein fester Tagesrhythmus; mit großen Lebensentscheidungen wie einer Hochzeit nichts überstürzen; sich nicht im Chaos verlieren."),
8:("Durchbruch und neue Höhen","Das wichtigste Jahr im Zyklus: Zeit für große Schritte im Beruf und bei den Finanzen, für Verantwortung und für die Früchte der letzten Jahre. Oft kommt jetzt zurück, was Sie sich früher erarbeitet haben. Wenn etwas geht, kann an seine Stelle etwas Neues treten.","Sich nicht von Ängsten leiten lassen; mit Plan und Ausdauer vorgehen; lernen, Aufgaben abzugeben."),
9:("Abschluss eines Zyklus","Ein Jahr der Bilanz und des Abschließens, eine Art Frühjahrsputz vor dem neuen Zyklus. Es kann sein, dass Sie sich von Menschen oder Projekten trennen, deren Zeit vorbei ist. Energie ist reichlich da, und es lohnt sich, sie in sinnvolle Aufgaben zu stecken.","Altes nicht in den neuen Zyklus mitnehmen, loslassen; wenn nötig, ruhig und bestimmt für sich einstehen."),
}
PM={
1:("Neubeginn","Ein Monat für Neuanfänge und eigene Initiative: Altes darf gehen, neue Menschen und Eindrücke dürfen kommen. Nehmen Sie sich Zeit für sich und Ihre Pläne: Schreiben Sie auf, was Sie in den nächsten neun Monaten erreichen möchten, und denken Sie an Ihre Träume. Umzüge, neue Bekanntschaften und Projekte sind möglich. Nehmen Sie das Steuer selbst in die Hand."),
2:("Beziehungen und Partnerschaft","In diesem Monat dürfen Sie einen Gang zurückschalten. Im Mittelpunkt stehen Menschen: Partnerschaft, Freundschaften, Kolleginnen und Kollegen. Gut für klärende Gespräche und dafür, alte Kontakte wieder aufleben zu lassen. Ihr Bauchgefühl ist jetzt oft ein guter Ratgeber. Wenn Zweifel an den Plänen vom letzten Monat aufkommen: Holen Sie sich gern Rat, aber lassen Sie sich nicht ausbremsen."),
3:("Lernen und unterwegs sein","Ein Monat für Reisen, neue Informationen und Weiterbildung: ein guter Zeitpunkt, um einen Kurs zu beginnen. Auch gut, um Ordnung in Aufgaben zu bringen, ein gutes Geschäft abzuschließen und Liegengebliebenes zu klären. Zügig handeln, aber mit Verstand."),
4:("Anpacken und Ziele erreichen","Ein Monat, in dem Sie die Dinge nüchtern sehen und Ihre Ergebnisse ehrlich einschätzen können. Eine gute Zeit, aus Ideen konkrete Schritte zu machen und Ihre Ziele regelmäßig aufzuschreiben. Es kann viel zu tun geben, darum tanken Sie zwischendurch auf: mit Bewegung, Ruhe und etwas Kreativem. Ohne klare Ziele kann es leicht zu Spannungen in Beziehungen und bei der Arbeit kommen."),
5:("Neue Kontakte und Weite","Ein Monat für Freiheit, Austausch und neue Kontakte: gut, um das eigene Projekt zu erweitern, zu reisen und wichtige Menschen kennenzulernen. Erzählen Sie ruhig von dem, was Sie wirklich erreicht haben. Dieser Monat ist etwas flatterhaft, vieles gleichzeitig und viel Gerede, deshalb hilft es, sich auf ein Ziel zu konzentrieren."),
6:("Zeit für Liebe","Ein Monat, in dem Liebe, Genuss und Erfolg möglich sind, besonders wenn Sie vorher fleißig waren. Gut für Beziehungen, Kreatives und die Suche nach einer Arbeit, die Ihnen wirklich liegt. Bringen Sie Begonnenes zu Ende und bleiben Sie dran: Kleine Versuchungen lenken sonst leicht ab."),
7:("Zeit für innere Veränderung","Ein Monat, um in sich hineinzuhorchen, innerlich zu wachsen und Neues über sich zu entdecken. Gut für ruhige Übungen, einen festen Rhythmus und Bewegung: Besser selbst für frischen Wind sorgen, als auf eine Krise zu warten. Gute Einfälle können kommen, und schwierige Aufgaben lösen sich vielleicht leichter. Verlieren Sie dabei den Alltag und Ihre Liebsten nicht aus dem Blick."),
8:("Ergebnisse und materieller Erfolg","Ein Monat, in dem ein Durchbruch bei Beruf und Finanzen möglich ist: Verhandlungen, Karriere, eigenes Projekt, stabilere Finanzen. Entscheidungen rund ums Geld können Ihnen leichter fallen. Oft profitieren jetzt die, die trotz Zweifeln ruhig weitergehen. Wichtig: Beziehungen und Gesundheit nicht dem Erfolg opfern."),
9:("Abschluss und für andere da sein","Ein gefühlvoller und lebendiger Monat, der letzte im Zyklus. Schließen Sie alte Aufgaben ab, ziehen Sie Bilanz, trennen Sie sich von Überflüssigem: Dingen, Gewohnheiten, alten Kränkungen. Gut, um anderen zu helfen, im Team zu arbeiten und Danke zu sagen. Was geht, macht oft Platz für Neues."),
}
PD={  # (коротко для строки дня, подробно для справочной страницы)
1:("Neuanfang: Ideen, Begegnungen, Ziele, Zeit für sich","Ein schöner Tag, um etwas Neues zu beginnen: ein Vorhaben, eine Bekanntschaft, eine Idee. Vielleicht kommt neuer Schwung in Ihre Pläne oder Beziehungen. Schauen Sie auf Ihre Ziele, frischen Sie sie auf und gönnen Sie sich ein Stück des Tages ganz für sich."),
2:("Begegnungen: Gespräche, sich und andere verstehen","Heute stehen Menschen im Mittelpunkt. Vielleicht ergibt sich eine wichtige Begegnung oder ein Gespräch, das eine Beziehung klärt, privat oder im Job. Ein guter Tag, um sich selbst und andere besser zu verstehen."),
3:("Lernen und Bewegung: Neues, unterwegs sein","Heute lohnt es sich, etwas Neues zu lernen oder unterwegs zu sein. Vielleicht ergibt sich sogar ein gutes Angebot. Der Tag mag Bewegung: Termine, Wege, Begegnungen. Zu Hause herumsitzen passt heute weniger."),
4:("Arbeit und Ordnung: Erledigen, Sport, Ruhe","Ein guter Tag zum Anpacken: Ideen und Lust auf Arbeit sind da. Man sieht heute schnell, was nicht perfekt ist, deshalb lieber nicht zu streng mit sich und anderen sein. Sport oder ein paar ruhige Minuten tun besonders gut."),
5:("Austausch: Menschen, Kontakte, eigene Projekte","Heute haben Sie Lust auf Menschen. Gut, um rauszugehen, sich zu zeigen und das eigene Projekt voranzubringen. Wichtige Fragen klären Sie heute am besten im Gespräch."),
6:("Genuss und Liebe: Erholung, Familie","Ein Tag zum Genießen: Erholung, Zeit mit dem Partner oder der Familie, etwas Schönes oder Kreatives. Wer den kleinen Versuchungen nicht ganz nachgibt, hat abends ein richtig gutes Gefühl."),
7:("Stille: Zeit für sich, gute Einfälle","Ein ruhiger Tag, der Ihnen Zeit für sich schenkt: Spaziergang, Lesen, Übungen. Ein wenig Struktur hilft, damit keine Anspannung aufkommt. Oft kommen an solchen Tagen gute Ideen, gerade bei dem, was Sie gerade beschäftigt."),
8:("Ergebnisse: Wichtiges voranbringen","Ein Tag, an dem Sie bei wichtigen Dingen gut vorankommen können, im Job wie privat. Was Sie heute ruhig und Schritt für Schritt angehen, kann zu einem schönen Ergebnis führen. Vertrauen Sie dabei auf Ihre Kraft."),
9:("Abschluss: Bilanz ziehen, anderen helfen","Ein guter Tag, um Dinge abzuschließen und kurz Bilanz zu ziehen. Nehmen Sie sich Zeit für die Menschen, mit denen Sie viel zu tun haben. Wer heute anderen hilft, bekommt oft selbst viel zurück."),
}

# Вторые варианты личного месяца для тарифов на полгода и год (когда число месяца повторяется)
PM2 = {
    1: "Wieder ein Monat des Anfangs, doch diesmal bringen Sie die Erfahrung der letzten Monate mit. Gut, an das anzuknüpfen, was schon gelungen ist, und den nächsten Schritt zu gehen: ein neues Projekt auf solider Grundlage, eine Weiterbildung, eine neue Bekanntschaft. Schreiben Sie auf, was Sie bis zum Ende Ihrer Laufzeit beginnen möchten.",
    2: "Zum zweiten Mal in Ihrer Laufzeit ein Monat der Beziehungen. Schauen Sie, was sich seit dem letzten Mal verändert hat: mit wem es wärmer geworden ist und wo ein Gespräch nötig ist. Gut für gemeinsame Vorhaben, Versöhnung und Vereinbarungen.",
    3: "Wieder ein Monat des Lernens und der Bewegung. Gut, zu vertiefen, was Sie zu lernen begonnen haben, oder dorthin zu reisen, wohin Sie schon lange wollten. Angebote sind möglich: Wählen Sie die, die Ihren Weg fortsetzen.",
    4: "Der zweite Monat der Ordnung in Ihrer Laufzeit. Vergleichen Sie mit dem letzten Mal: Was steht schon fest, und was ist wieder auseinandergeraten? Gut, das System zu festigen, das funktioniert, und loszulassen, was sich nicht bewährt hat.",
    5: "Wieder ein Monat des Austauschs und der Erweiterung. Gut, auf Menschen zuzugehen, mit denen es spannend war, und Ihr Vorhaben einen Schritt voranzubringen. Neue Kontakte können Sie diesmal mit mehr Erfahrung auswählen.",
    6: "Zum zweiten Mal ein Monat der Liebe und Fürsorge. Schauen Sie, ob es in Ihrem Leben genug Wärme und Genuss gibt. Gut, Zeit mit lieben Menschen zu verbringen, es zu Hause gemütlicher zu machen und ohne schlechtes Gewissen für sich zu sorgen.",
    7: "Wieder ein Monat der Stille und der inneren Arbeit. Gut, zu prüfen, wo Sie inzwischen angekommen sind, und in sich hineinzuhören. Antworten können in der Stille kommen, beim Spazierengehen oder bei Übungen.",
    8: "Der zweite Monat der Ergebnisse in Ihrer Laufzeit. Gut, die Früchte der letzten Monate zu ernten und wichtige Entscheidungen zu Geld und Vorhaben zu treffen. Stützen Sie sich auf die Erfahrung aus dem letzten Monat der Ergebnisse.",
    9: "Wieder ein Monat des Abschlusses. Gut, zu schauen, was von dem Begonnenen schon abgeschlossen werden kann und was Sie loslassen dürfen. Helfen Sie jemandem mit Rat oder Tat: Auch das gehört zur Bilanz.",
}
ME2 = {
    1: ("Zeit für einen neuen Anfang", ["Begonnenes auf neuer Ebene fortsetzen", "Eine mutige Entscheidung", "Zeit für sich"], "Ich beginne neu und stütze mich auf alles, was ich schon gelernt habe."),
    2: ("Zeit für Nähe und Vereinbarungen", ["Ein wichtiges Gespräch", "Ein gemeinsames Vorhaben", "Sich selbst auch neben anderen hören"], "Ich gestalte Beziehungen, in denen ich mich ruhig und geborgen fühle."),
    3: ("Zeit, Wissen zu vertiefen", ["Weiterlernen", "Ein neuer Ort oder eine Reise", "Erzählen, was Sie können"], "Ich wachse, wenn ich lerne und teile, was ich weiß."),
    4: ("Zeit, das System zu festigen", ["Den eigenen Tagesablauf prüfen", "Ordnung bei Geld und Unterlagen", "Schlaf und Gesundheit"], "Meine kleinen täglichen Schritte werden zu einem festen Fundament."),
    5: ("Zeit für neue Verbindungen", ["Ein Treffen mit den richtigen Menschen", "Von Ihrem Vorhaben erzählen", "Ein neuer Ort oder eine neue Erfahrung"], "Ich bin offen für Menschen und Möglichkeiten, die zu mir passen."),
    6: ("Zeit für Wärme und Geborgenheit", ["Zeit mit meinen Liebsten", "Genuss ohne Eile", "Gut für mich sorgen"], "Ich erlaube mir, Fürsorge so leicht anzunehmen, wie ich sie schenke."),
    7: ("Zeit, den Weg zu prüfen", ["Ruhe und Zeit für mich", "Meine Ziele überprüfen", "Eine Übung oder Lesen"], "Ich höre mich selbst und vertraue dem, was ich fühle."),
    8: ("Zeit, Ergebnisse zu ernten", ["Eine wichtige Entscheidung", "Ein finanzieller Schritt", "Die eigenen Erfolge anerkennen"], "Ich sehe die Ergebnisse meiner Mühe und nehme sie dankbar an."),
    9: ("Zeit, abzuschließen und Platz zu schaffen", ["Eine wichtige Sache abschließen", "Überflüssiges loslassen", "Menschen danken"], "Ich schließe in Ruhe ab und schaffe Platz für Neues."),
}
