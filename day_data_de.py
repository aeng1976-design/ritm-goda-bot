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
ME={1:("Zeit für Neuanfänge",["Ein neues Projekt oder Ziel beginnen","Entscheidungen selbst treffen","Mutige erste Schritte"],"Ich erlaube mir, Neues zu beginnen. Ich vertraue meinen Entscheidungen und gehe mutig die ersten Schritte zu dem Leben, das ich erschaffen möchte."),
2:("Zeit für Partnerschaft und Zusammenarbeit",["Herzliche Beziehungen","Zuhören, ohne sich selbst zu verlieren","Gemeinsam statt allein"],"Ich wähle Beziehungen, in denen es Respekt, Unterstützung und Gegenseitigkeit gibt. Ich kann anderen zuhören, ohne mich selbst zu verlieren."),
3:("Zeit, sich zu zeigen · Kreativität",["Etwas Kreatives ausprobieren","Über sich und die eigene Arbeit sprechen","Neue Eindrücke"],"Ich erlaube mir, strahlend, kreativ und sichtbar zu sein. Meine Stimme zählt, und meine Ideen verdienen es, verwirklicht zu werden."),
4:("Zeit, Ordnung zu schaffen",["Ordnung zu Hause und in den Finanzen","Ein stabiler Tagesablauf","Gesundheit und Schlaf"],"Ich schaffe ein festes Fundament für meine Zukunft. Meine täglichen Schritte bringen mich meinen großen Zielen näher."),
5:("Zeit für Veränderung · neues Wissen",["Neues lernen","Eine Reise oder ein neuer Ort","Offen für neue Menschen"],"Ich bin offen für neue Möglichkeiten. Ich erlaube mir, mich zu verändern, die Welt zu entdecken und meinen eigenen Weg zu wählen."),
6:("Zeit für Liebe und Fürsorge",["Zeit mit den Liebsten","Gemütlichkeit zu Hause","Selbstfürsorge"],"Ich verdiene Liebe, Aufmerksamkeit und Fürsorge. Ich schaffe Harmonie um mich herum, ohne meine eigenen Bedürfnisse zu vergessen."),
7:("Zeit, auf sich selbst zu hören",["Stille und Zeit für sich","Die Ziele überprüfen","Lesen, lernen, nachdenken"],"Ich vertraue mir und meinem Gefühl. Ich erlaube mir, langsamer zu werden, Antworten zu finden und das zu wählen, was mir wirklich wichtig ist."),
8:("Zeit für große Entscheidungen · Geld",["Ein Finanzplan","Wichtige Entscheidungen und Vereinbarungen","Für den eigenen Wert einstehen"],"Ich erkenne meine Kraft und meinen Wert. Ich kann mir große Ziele setzen, verantwortungsvolle Entscheidungen treffen und Möglichkeiten für mein Wachstum schaffen."),
9:("Zeit, abzuschließen und loszulassen",["Begonnenes abschließen","Aussortieren und Überflüssiges loslassen","Dankbar zurückblicken"],"Ich nehme meine Erfahrungen dankbar an. Ich erlaube mir, Altes abzuschließen, Überflüssiges loszulassen und Raum für ein neues Kapitel meines Lebens zu schaffen.")}
SH={1:"Anfang",2:"Partnerschaft",3:"Kreativität",4:"Ordnung",5:"Veränderung",6:"Liebe, Fürsorge",7:"Stille",8:"Geld, Entscheidungen",9:"Abschluss"}
EG={0:("Ruhephase und Neuordnung","Eine Zeit, in der es mehr Hindernisse und weniger Kraft geben kann: eine Zeit der Wahl. Wer an sich arbeitet, kann aus dem Tiefpunkt den Anfang eines Aufschwungs zu Erfolg, Liebe und Glück machen. Wichtig: Kräfte gut einteilen, Schlüsse ziehen, innerlich wachsen und sich mit Menschen umgeben, bei denen Sie sich sicher fühlen.","Keine großen Risiken eingehen; Vorsorge für die Gesundheit; Bewegung und Zeit in der Natur; Menschen, die Sie unterstützen."),
1:("Zeit für sich und Neuanfang","Die innere Energie kann gering sein, Zeit, bei sich zu sein. Ein langsamer Aufstieg nach schwierigen Zeiten ist möglich. Initiative und Ausdauer können gute Veränderungen anstoßen: ein neues Projekt, Weiterbildung, Arbeit.","Kleine tägliche Schritte statt großer Sprünge; nicht in Mutlosigkeit verfallen."),
2:("Langsames, stabiles Wachstum","Geduld ist gefragt. Günstig für neue Bekanntschaften und Beziehungen, Kommunikation und Vereinbarungen.","Sich vor emotionaler Belastung schützen, negativen Gedanken keinen Raum geben."),
3:("Veränderung und Sichtbarkeit","Ansichten und Ziele können sich ändern, neue Kontakte entstehen; Zeit, sich zu zeigen und Pläne zu schmieden.","Pläne gründlich durchdenken, Risiken abwägen."),
4:("Stabilität und Aufbau","Stabilität, Komfort, beruflicher Aufstieg und eine neue Einkommensquelle sind möglich. Ein Jahr sorgfältiger Arbeit; auf dem Aufstieg ist ein Umzug oder Wohnungskauf möglich.","Den Fokus auf Selbstentwicklung und Gesundheit legen, besonders im Abstieg."),
5:("Veränderung und Bewegung","Eine Zeit, die lebendig und ereignisreich, aber unbeständig sein kann: Reisen, neue Menschen, Lernen, die Suche nach sich selbst.","Vorsicht und Umsicht."),
6:("Harmonie und Wohlbefinden","Vertrauen, gegenseitige Hilfe, Liebe. Die Arbeit kann Freude machen und ein stabiles Einkommen bringen.","Disziplin und Dinge zu Ende bringen; Streit vermeiden."),
7:("Selbsterkenntnis und Sprung","Wunsch nach innerem Wachstum, Interesse an Psychologie und Wissen; innehalten und die Richtung prüfen; im Aufstieg ein großer Sprung nach vorn.","Ziele ordnen, Abstand vom Alltagstrubel gewinnen."),
8:("Höhepunkt der Fruchtbarkeit","Eine der ertragreichsten Zeiten: Geschäft, Investitionen, Finanzen, rechtliche Fragen. Das Materielle steht im Vordergrund, deshalb sind Meinungsverschiedenheiten mit nahestehenden Menschen möglich.","Die Zeit voll nutzen, aber nicht auf Kosten der Beziehungen; Verträge prüfen."),
9:("Innerer Aufschwung","Neue Menschen, Liebe, die Früchte der Arbeit genießen; Ziele lassen sich leichter erreichen, Höhepunkt der Möglichkeiten.","Die Energie auf das lenken, was wirklich wichtig ist.")}
DPLUS={0:"Balance und Prüfung der Stabilität; Zeit, Dinge zu überdenken",1:"Beginn neuer Möglichkeiten, kleine Geschenke, persönliches Wachstum; am Selbstwert arbeiten",
2:"Mehr Energie, Hilfe von Kollegen, Geld kommt; Freundschaft, steigendes Einkommen",3:"Glück, Kreativität, Lösung schwieriger Situationen, neue Anfänge",
4:"Neue Kontakte, lukrative Verträge; gut für einen Gesundheitscheck",5:"Liebe und Reisen, Lernen, wachsendes Ansehen, kreative Erfolge",
6:"Romantik und finanzielles Wachstum, Zeit für sich",7:"Persönliches Glück, Erfolg in allen Dingen",8:"Einkommen und Geschäfte, Wachstum, Ausbau",
9:"Gesundheit und Karriere: richtige Entscheidungen, Gewinn",10:"Offene Wege: Umzüge, Lernen, Reisen, Anerkennung",11:"Wichtige Ereignisse in Familie und Beruf",
12:"Neue Position, Prämien, mehr Einkommen und Ansehen",13:"Finanzielle Veränderungen, Kauf einer Immobilie",14:"Höhepunkt des Glücks: Erfolg in allen Bereichen"}
DMINUS={1:"Kleine Verluste, Klatsch: vorsichtig mit öffentlichen Auftritten, keine Konflikte",2:"Wenig Kraft, Verletzungsgefahr: auf sich achten",
3:"Fehlentscheidungen: logisch statt impulsiv handeln",4:"Gefühl, den Halt zu verlieren: auf die Gesundheit achten, nichts riskieren",
5:"Risiken im Alltag und in Beziehungen: nichts Teures kaufen, Konflikte meiden",6:"Streit ums Geld: Diskussionen vermeiden, auf den eigenen Biorhythmus hören",
7:"Spannungen in der Familie: an der Beziehung arbeiten, keine überstürzten Entscheidungen",8:"Finanzielle Engpässe: Ausgaben kontrollieren, keine großen Anschaffungen",
9:"Klatsch, Misstrauen: das Umfeld genau beobachten",10:"Schwere Zeit: auf Gesundheit und Ruf achten, keine Kredite, Umzüge oder riskanten Entscheidungen"}
def dtext(d): return DPLUS[min(d,14)] if d>=0 else DMINUS[min(-d,10)]
SUN={0:"Sonne 0: Neubeginn, Werte neu ordnen; auf die Gesundheit achten",3:"Sonne 3: Familienereignisse",6:"Sonne 6: Familie, gut für Beziehungen",9:"Sonne 9: Familie, gut für Beziehungen",
15:"Sonne 15: Familie und Beziehungen",18:"Sonne 18: Familie und Beziehungen",7:"Sonne 7: familiäre Bindungen, ein Umzug ist möglich",10:"Sonne 10: Erfolg, Anerkennung, Karriere; aktiv handeln",
13:"Sonne 13: finanzielle Zeit; große Anschaffungen, Kredite ablösen",16:"Sonne 16: Familie, neue Projekte"}
MOON={4:"Mond 4: empfindlich für die Gesundheit; vor Verletzungen schützen",7:"Mond 7: Lektionen durch den Partner; vorsichtig im Straßenverkehr",13:"Mond 13: Gefahr von Fehlentscheidungen; Wichtiges verschieben",16:"Mond 16: Spannungen in Familie und Finanzen; nichts übers Knie brechen"}
WD=["Montag","Dienstag","Mittwoch","Donnerstag","Freitag","Samstag","Sonntag"]
WDs=["Mo","Di","Mi","Do","Fr","Sa","So"]
MN=['',"Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"]
MNg=['',"Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"]
YARC={4:("Der Herrscher","Struktur, Verantwortung, Ordnung und ein eigenes Projekt. Ein Jahr, in dem es wichtig ist, das eigene Leben in die Hand zu nehmen: selbst entscheiden, ein System aufbauen, Ordnung in Arbeit und Finanzen bringen.","Nicht hart werden und nicht alles kontrollieren wollen; die Energie mit Kreativität, Tanz und Selbstfürsorge weicher machen."),
5:("Der Hierophant","Wissen, Lehren, Begleiten, Traditionen und Familie. Ein Jahr zum Lernen und Lehren: Kurse, andere unterrichten, die eigene Erfahrung ordnen, mit Älteren und mit Familienwerten arbeiten.","Nicht belehren und die eigene Meinung nicht aufdrängen; die Wahl anderer respektieren; Weiterbildungen zu Ende bringen."),
7:("Der Wagen","Bewegung, Ziel, Tempo, Reisen. Ein Jahr, in dem es wichtig ist zu wissen, wohin man geht, und selbst loszugehen statt zu warten. Gut für Lernen, Reisen und aktive Schritte im Beruf.","Nicht hetzen und sich nicht überlasten; sich nicht zu viele verschiedene Ziele setzen; Kurs auf das eine Hauptziel halten."),
8:("Die Gerechtigkeit","Ehrlichkeit, Ordnung, Vereinbarungen, Geld und Recht. Ein Jahr nach dem Prinzip „Was man sät, das erntet man“: vieles kommt gerecht zurück. Gut für Dokumente, Verträge und Ordnung in den Finanzen.","Kein Geld verleihen oder leihen; weder sich noch andere täuschen; Versprechen halten; den Kampf um Gerechtigkeit dort loslassen, wo er nicht Ihrer ist.")}
VED={5:("Veränderung und Erweiterung","Das fünfte Jahr im neunjährigen Zyklus: die Mitte des Weges, eine Zeit der Veränderung, der Freiheit, neuer Bekanntschaften und Begegnungen. Gut, um den Kreis zu erweitern, zu reisen und von echten Erfolgen zu erzählen.","Sich nicht verzetteln und Begonnenes nicht abbrechen; die Balance zwischen Neuem und Verpflichtungen halten."),
8:("Geld, Macht, Ergebnis","Das achte Jahr im neunjährigen Zyklus: ein Jahr, um Ergebnisse zu ernten, zu verdienen, Verantwortung zu übernehmen und große Entscheidungen zu treffen. Das Materielle steht im Vordergrund.","Nicht auf Kosten von Beziehungen und Gesundheit; Ehrlichkeit in Geldfragen; nicht mit fremdem Geld riskieren.")}
YARC[9]=("Der Eremit","Weisheit, Tiefe, Rückzug und Bilanz. Ein Jahr, in dem es wichtig ist, innezuhalten, auf sich zu hören, die eigene Erfahrung zu ordnen und zu entscheiden, was Sie mit anderen teilen möchten. Gut für Lernen, tiefe Arbeit, spirituelle Übungen und Begleitung anderer.","Sich nicht isolieren und nicht vor Menschen verstecken; aus freiem Willen helfen, ohne die Retterrolle; nach der Stille wieder unter Menschen gehen.")
VED[9]=("Abschluss des Zyklus","Das neunte und letzte Jahr im neunjährigen Zyklus: Zeit, Bilanz zu ziehen, Begonnenes abzuschließen und Überflüssiges loszulassen: Aufgaben, Dinge, Beziehungen, die sich überlebt haben. Gut, um zu helfen, Erfahrung zu teilen und den Boden für einen Neustart 2028 vorzubereiten.","Nichts Neues mit großem Aufwand beginnen und nicht am Alten festhalten; abschließen statt abbrechen; Kraft für den neuen Zyklus sparen.")

# ---- Дополнение 03.11.2026: тексты для остальных арканов года и личных лет.
# ЧЕРНОВИК на основе кратких значений ARK/ME. Сверить с учебником перед отправкой клиенту.
_YARC_ADD={
1:("Der Magier","Wille, Anfang und eigene Initiative. Ein Jahr, in dem vieles von Ihrer Entscheidung abhängt, anzufangen: neue Projekte, Lernen, die Fähigkeit, sich zu zeigen.","Sich nicht in vielen Anfängen verzetteln; Vorhaben bis zum ersten Ergebnis bringen."),
2:("Die Hohepriesterin","Intuition, inneres Wissen, Stille. Ein Jahr, in dem die Antworten eher von innen kommen: gut für Lernen, Beobachten und die Arbeit mit Wissen.","Sich nicht verschließen und nicht alles in sich behalten; Vorahnungen durch Taten prüfen."),
3:("Die Herrscherin","Fülle, Weiblichkeit, Kreativität und Fürsorge. Ein Jahr des Wachstums, der Schönheit und der Früchte: gut für Familie, Zuhause, kreative Projekte und Geld durch Freude.","Nicht in Übermaß und Ausgaben verfallen; für andere sorgen, ohne sich selbst zu vergessen."),
6:("Die Liebenden","Wahl, Liebe und Beziehungen. Ein Jahr, in dem es wichtig ist, mit dem Herzen, aber bewusst zu wählen: Beziehungen, Partnerschaft, Entweder-oder-Entscheidungen.","Die Wahl nicht aufschieben und nicht anderen überlassen; sich nicht für Anerkennung aufopfern."),
10:("Das Rad des Schicksals","Wandel, Glück, neue Wendungen. Ein Jahr der Bewegung und der Möglichkeiten, in dem Ereignisse schneller werden und sich vieles von selbst verändern kann.","Nicht am Alten festhalten; Chancen nutzen, aber nicht nur auf das Glück hoffen."),
11:("Die Kraft","Energie, Mut, innere Stärke. Ein Jahr, in dem die Kraft für große Aufgaben reichen kann, wenn man sie ruhig und mit Liebe einsetzt.","Keinen Druck machen und sich nicht verausgaben; den Körper schonen, Kraft mit Sanftheit verbinden."),
12:("Der Gehängte","Pause, neuer Blick, Dienst an anderen. Ein Jahr, in dem die Ereignisse langsamer werden können, damit Sie das Leben anders betrachten und alte Ansichten loslassen.","Die Ereignisse nicht drängen und sich nicht aufopfern; die Pause zum Nachdenken nutzen."),
13:("Der Tod","Das Ende des einen und der Anfang des anderen. Ein Jahr tiefer Veränderungen: etwas kann gehen und Platz für Neues machen.","Nicht an dem festhalten, was zu Ende ist; die Gesundheit schonen, Gewohnheiten erneuern."),
14:("Die Mäßigkeit","Balance, Ruhe, Harmonie. Ein Jahr, in dem es wichtig ist, in allem Maß zu halten: bei Arbeit, Erholung, Gefühlen und Ausgaben.","Nicht in Extreme verfallen; auf Gesundheit, Rhythmus und Schlaf achten."),
15:("Der Teufel","Geld, Versuchungen, Ängste und Einfluss. Ein Jahr großer Möglichkeiten in der materiellen Welt und eine Prüfung in Sachen Abhängigkeiten.","Versuchungen und Manipulation nicht nachgeben; den eigenen Ängsten ehrlich ins Auge sehen; keine Abenteuer mit Geld."),
16:("Der Turm","Umbau, Erneuerung der Grundlagen. Ein Jahr, in dem zusammenbrechen kann, was auf schwachem Fundament stand, damit Stabileres entstehen kann.","Sich unvermeidlichen Veränderungen nicht widersetzen; keine riskanten Investitionen; sich vor Verletzungen schützen."),
17:("Der Stern","Hoffnung, Talent, Anerkennung. Ein Jahr, in dem Sie Ihre Talente zeigen, träumen und sich anderen Menschen zeigen können.","Nicht in den Wolken schweben; Träume in konkrete Schritte verwandeln."),
18:("Der Mond","Gefühle, Intuition, Ängste. Ein Jahr der Emotionen und inneren Entdeckungen, in dem vieles verborgen ist und es wichtig ist, sich selbst zu vertrauen.","Ängsten und Illusionen nicht nachgeben; Informationen prüfen; auf das seelische Gleichgewicht achten."),
19:("Die Sonne","Freude, Erfolg, Anerkennung, Wärme. Ein Jahr, um sich zu zeigen, Talente sichtbar zu machen und andere zu inspirieren. Gut für Projekte, Familie und Freundschaften.","Nicht ausbrennen und nicht ständig im Mittelpunkt stehen wollen; Freude teilen, statt etwas zu beweisen."),
20:("Das Gericht","Erwachen, Familie und Vorfahren, eine neue Stufe. Ein Jahr, in dem es wichtig ist zu verstehen, was wirklich Ihres ist, und sich mit Familienthemen zu beschäftigen.","Nicht nach den Erwartungen anderer leben; mit der Vergangenheit Frieden schließen, statt über sie zu urteilen."),
21:("Die Welt","Weite, Vollendung, Grenzen erweitern. Ein Jahr, in dem eine große Etappe endet und eine neue Ebene beginnt: Reisen, neue Menschen, weite Pläne.","Sich nicht verzetteln; Begonnenes abschließen, bevor Neues beginnt."),
22:("Der Narr","Freiheit, Leichtigkeit, ein neuer Weg. Ein Jahr, in dem man mit einem leeren Blatt beginnen, Neues ausprobieren und leichter leben möchte.","Nicht verantwortungslos handeln; Leichtigkeit mit Bewusstsein verbinden."),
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
1:("Die eigene Kraft finden","Der Beginn eines neuen neunjährigen Zyklus: Erholung, neue Energie und Lust auf Neues. Was Sie in diesem Jahr säen, kann Ihnen in den nächsten neun Jahren Früchte tragen. Zeit, darüber nachzudenken, wie Sie diese Jahre leben möchten: was Sie im Beruf erreichen, wie viel Sie verdienen und wie Ihr Privatleben aussehen soll.","Ziele aufschreiben und den neuen Zyklus planen; das Alte nicht mitschleppen."),
2:("Beziehungen, Verständnis und Balance","Ein Jahr der Zusammenarbeit und Partnerschaft: Beziehungen lassen sich verbessern, der Wunsch nach einer neuen Verbindung entsteht. Ein ruhiges Jahr, doch Zweifel, Zwiespalt und ein Gefühl der Unsicherheit sind möglich. Ein Jahr, in dem Sie sich und andere besser verstehen und Ihre Denkweise ändern können.","Lernen, Beziehungen zu gestalten; nicht in Mutlosigkeit verfallen; sich selbst verstehen."),
3:("Beruflicher Erfolg und neues Wissen","Eines der besten Jahre im Zyklus für Erfolg in allen Bereichen: Die Energie kann reichen, um umzusetzen, was Sie sich zu Beginn des Zyklus vorgenommen haben. Gut für neue Verbindungen und Kontakte, Lernen, Reisen und Umzüge. Familien, die in diesem Jahr gegründet werden, gelten als besonders stabil.","Nicht darauf warten, dass sich alles von selbst ergibt; weniger Worte und große Pläne, mehr Taten."),
4:("Zwischen Mystik und Wirklichkeit","Ein Jahr, in dem Illusionen fallen: Das Leben kann Ihnen die Augen öffnen für das, was Sie bisher in Beziehungen, Finanzen, Beruf oder Gesundheit nicht bemerkt haben. Ein Jahr produktiver Arbeit und neuer Projekte.","Lernen, sich persönliche Ziele zu setzen: sie von Hand aufschreiben und regelmäßig wiederholen. Ohne Ziele kann das Jahr mehr Veränderungen bringen, als Ihnen lieb ist."),
5:("Kommunikation und neue Möglichkeiten","Die Mitte des Zyklus: Zeit, den eigenen Einfluss durch Austausch und neue Vereinbarungen zu erweitern. Neue Möglichkeiten können auftauchen, und es ist wichtig, sie zu nutzen. Ein ideales Jahr, um das eigene Projekt zu entwickeln und bekannt zu machen, für gemeinsame Vorhaben und fehlendes Wissen.","Nicht kühl und berechnend werden; die Beziehung zum Partner pflegen und keinen Groll ansammeln."),
6:("Liebe, Genuss und Erfolg","Ein Jahr der Liebe, der Romantik und großer Versuchungen. Viele Wünsche können sich leichter erfüllen, wenn Sie in Richtung Ihrer Ziele handeln. Wer schon in einer Beziehung ist, für den ist es eine Prüfung der Beständigkeit.","Nicht der Bequemlichkeit und übermäßigem Genuss nachgeben; Disziplin halten, dann kann das Jahr großzügig belohnen."),
7:("Inneres Wachstum und Wandlung","Ein nicht einfaches, „langsames“ Jahr der Zweifel und der Suche nach Antworten: Es fällt schwerer, sich auf praktische Aufgaben und Geld zu konzentrieren. Alte Kränkungen können hochkommen, es passieren Dinge, die schwer zu erklären sind. Ein gutes Jahr für inneres Wachstum, Übungen und Kreativität; mit Disziplin für Geist und Körper ist ein echter Durchbruch möglich.","Mehr Disziplin, Bewegung und feste Abläufe; mit der Hochzeit nicht eilen; nicht in Chaos und Zerstreuung verfallen."),
8:("Durchbruch und neue Gipfel","Das wichtigste Jahr im Zyklus: Zeit für den Durchbruch in der materiellen Welt, für Führung und die Früchte der Arbeit vergangener Jahre. Oft kommt in diesem Jahr, was Sie sich früher erarbeitet haben. Wenn etwas geht, kann an seine Stelle etwas Neues kommen.","Sich nicht von Ängsten leiten lassen; Disziplin und strategisches Denken entwickeln; lernen zu delegieren."),
9:("Aktives Handeln und Abschluss des Zyklus","Ein Jahr der Bilanz und des Abschlusses, eine „Reinigung“ vor dem neuen Zyklus. Trennungen von Menschen und Projekten, deren Zeit vorbei ist, sind möglich. Es ist viel Energie da, und es ist wichtig, sie in Taten zu lenken.","Die Vergangenheit nicht in den neuen Zyklus mitnehmen, loslassen; wenn nötig ruhig und bestimmt für sich einstehen."),
}
PM={
1:("Erneuerung und Neubeginn","Zeit für Neuanfänge und Initiative: Altes kann gehen, neue Menschen und Eindrücke können kommen. Schenken Sie sich und Ihrer Planung Aufmerksamkeit: Schreiben Sie Ihre Ziele für die nächsten neun Monate auf, kehren Sie zu Ihren Träumen zurück. Umzüge, neue Bekanntschaften und Projekte sind möglich. Nehmen Sie das Leben in die Hand und ergreifen Sie die Initiative."),
2:("Beziehungen und Partnerschaft","Zeit, langsamer zu werden und auf Beziehungen zu achten: eine Partnerschaft finden oder alte Verbindungen pflegen, privat und beruflich. Das Herz ist offen für Nähe, die Intuition ist besonders stark. Zweifel an den Ideen des letzten Monats sind möglich: Holen Sie sich gern Rat, aber lassen Sie sich von Unsicherheit nicht aufhalten."),
3:("Neues Wissen und Reisen","Ein Monat der Reisen, wertvoller neuer Informationen und des Lernens: gut, um Kurse zu beginnen. Geeignet für Organisation und Führung: Ordnung in die Aufgaben bringen, ein gutes Geschäft abschließen, alte Fragen klären. Schnell, aber überlegt handeln, ohne Trägheit."),
4:("Arbeit und Ziele erreichen","Ein Monat, in dem es leichter fällt, die Welt ungeschönt zu sehen und die eigenen Ergebnisse nüchtern einzuschätzen. Eine gute Zeit, Ideen in konkrete Schritte zu verwandeln und Ziele regelmäßig aufzuschreiben. Es können viele Aufgaben sein, deshalb halten Sie Ihre Energie mit Bewegung, Meditation und Kreativität aufrecht. Ohne klare Ziele kann diese Energie Spannungen in Beziehungen und Aufgaben bringen."),
5:("Erweiterung und neue Kontakte","Zeit für Freiheit, Austausch und neue Verbindungen: gut, um das eigene Projekt zu erweitern, für Reisen und wichtige Bekanntschaften. Sie können von Ihren echten Erfolgen erzählen. Die Energie 5 ist „windig“: viele Dinge gleichzeitig und leere Gespräche, deshalb üben Sie, sich auf ein Ziel zu konzentrieren."),
6:("Zeit der Liebe","Ein Monat, in dem Liebe, Genuss und Erfolg möglich sind, besonders wenn Sie vorher fleißig gearbeitet haben. Gut für Beziehungen, Kreativität und die Suche nach einer Arbeit, die Sie lieben. Bringen Sie Dinge zu Ende und halten Sie Disziplin: Versuchungen können vom Weg abbringen."),
7:("Zeit der Wandlung","Ein Monat der Selbstreflexion, des inneren Wachstums und innerer Entdeckungen. Gut für Übungen, feste Abläufe und Bewegung: Es ist besser, sich selbst „wachzurütteln“, als auf eine Krise zu warten. Einsichten können kommen, schwierige Aufgaben sich leichter lösen. Verlieren Sie dabei den Alltag und Ihre Liebsten nicht aus den Augen."),
8:("Ergebnisse und materieller Erfolg","Ein Monat, in dem ein Durchbruch im Materiellen möglich ist: Verhandlungen, Karriere, Ausbau des eigenen Projekts, stabilere Finanzen. Entscheidungen über Geld können leichter fallen. Oft unterstützt diese Energie alle, die trotz Ängsten und Zweifeln ruhig vorangehen. Wichtig ist, für das Ergebnis weder Beziehungen noch Gesundheit zu opfern."),
9:("Abschluss und Dienst an anderen","Ein emotionaler und energiereicher Monat, der letzte im Zyklus. Schließen Sie alte Aufgaben ab, ziehen Sie Bilanz, lassen Sie überflüssige Dinge, Gewohnheiten und Kränkungen los. Gut, um anderen zu helfen, im Team zu arbeiten und zu danken. Was geht, macht oft Platz für Neues."),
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
