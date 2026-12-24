"""Texts of the class trial in Bosnian and Serbian. The English original is the key."""

LANGUAGES = ("en", "bs", "sr")

WORDS = {
    # Learner: entering
    "Enter your code": ("Upiši svoju šifru", "Упиши своју шифру"),
    "Code": ("Šifra", "Шифра"),
    "Start": ("Počni", "Почни"),
    "This code is not on the list. Check all four digits.": (
        "Te šifre nema na spisku. Provjeri sve četiri cifre.",
        "Те шифре нема на списку. Провери све четири цифре."),
    "Too many attempts. Wait a minute.": (
        "Previše pokušaja. Sačekaj jedan minut.", "Превише покушаја. Сачекај један минут."),
    "No connection. Check the Wi-Fi and try again.": (
        "Nema veze. Provjeri Wi-Fi i pokušaj ponovo.", "Нема везе. Провери Wi-Fi и покушај поново."),
    "Something went wrong. Try again.": (
        "Nešto nije uspjelo. Pokušaj ponovo.", "Нешто није успело. Покушај поново."),

    # Learner: solving
    "Question {n} of {total}": ("Zadatak {n} od {total}", "Задатак {n} од {total}"),
    "Solve the equation": ("Riješi jednačinu", "Реши једначину"),
    "First solution": ("Prvo rješenje", "Прво решење"),
    "Second solution": ("Drugo rješenje", "Друго решење"),
    "If there is only one solution, leave the second box empty.": (
        "Ako postoji samo jedno rješenje, drugo polje ostavi prazno.",
        "Ако постоји само једно решење, друго поље остави празно."),
    "Hint": ("Pomoć", "Помоћ"),
    "See the solution": ("Pogledaj rješenje", "Погледај решење"),
    "Check a step": ("Provjeri korak", "Провери корак"),
    "Optional. A checked step counts as help.": (
        "Nije obavezno. Provjera koraka se računa kao pomoć.",
        "Није обавезно. Провера корака се рачуна као помоћ."),
    "Check": ("Provjeri", "Провери"),
    "Check answer": ("Provjeri odgovor", "Провери одговор"),
    "Number pad": ("Tastatura", "Тастатура"),
    "Delete": ("Obriši", "Обриши"),
    "Minus": ("Minus", "Минус"),
    "Fraction bar": ("Razlomačka crta", "Разломачка црта"),
    "Next box": ("Sljedeće polje", "Следеће поље"),
    "Enter at least one number.": ("Upiši bar jedan broj.", "Упиши бар један број."),
    "Check the notation. Enter a whole number, a fraction such as 3/4 or a decimal such as 0,75. "
    "This attempt was not counted.": (
        "Provjeri zapis. Upiši cijeli broj, razlomak kao 3/4 ili decimalni broj kao 0,75. "
        "Ovaj pokušaj se ne broji.",
        "Провери запис. Упиши цео број, разломак као 3/4 или децимални број као 0,75. "
        "Овај покушај се не броји."),
    "Enter the exact value as a fraction, such as 3/4. This attempt was not counted.": (
        "Upiši tačnu vrijednost kao razlomak, na primjer 3/4. Ovaj pokušaj se ne broji.",
        "Упиши тачну вредност као разломак, на пример 3/4. Овај покушај се не броји."),
    "This question has changed.": (
        "Zadatak se u međuvremenu promijenio.", "Задатак се у међувремену променио."),
    "Correct!": ("Tačno!", "Тачно!"),
    "Solution": ("Rješenje", "Решење"),
    "Follow each step. Then solve a similar equation on your own.": (
        "Prati svaki korak. Zatim samostalno riješi sličnu jednačinu.",
        "Прати сваки корак. Затим самостално реши сличну једначину."),
    "Follow each step. Your teacher can see that this one needs more practice.": (
        "Prati svaki korak. Nastavnik vidi da ovo treba još vježbati.",
        "Прати сваки корак. Наставник види да ово треба још вежбати."),
    "Solve a similar equation": ("Riješi sličnu jednačinu", "Реши сличну једначину"),
    "Next question": ("Sljedeći zadatak", "Следећи задатак"),
    "Finish": ("Završi", "Заврши"),
    "Done. Thank you!": ("Kraj. Hvala ti!", "Крај. Хвала ти!"),
    "Equations solved: {n} of {total}": (
        "Riješene jednačine: {n} od {total}", "Решене једначине: {n} од {total}"),
    "The trial is closed. Thank you!": ("Proba je završena. Hvala ti!", "Проба је завршена. Хвала ти!"),

    # Learner: Pilot C
    "I do not know": ("Ne znam", "Не знам"),
    "There are no real solutions": ("Nema realnih rješenja", "Нема реалних решења"),
    "Send answer": ("Pošalji odgovor", "Пошаљи одговор"),
    "Your answer: {answer}. You cannot change it later. Send it?": (
        "Tvoj odgovor: {answer}. Kasnije ga ne možeš promijeniti. Poslati?",
        "Твој одговор: {answer}. Касније га не можеш променити. Послати?"),
    "Yes, send": ("Da, pošalji", "Да, пошаљи"),
    "Skip this question permanently?": ("Preskočiti zadatak bez povratka?", "Прескочити задатак без повратка?"),
    "Yes, skip": ("Da, preskoči", "Да, прескочи"),
    "Go back": ("Nazad", "Назад"),
    "Saved. Solve the next equation": ("Sačuvano. Riješi sljedeću jednačinu", "Сачувано. Реши следећу једначину"),
    "The answer is not correct or not complete yet.": (
        "Odgovor još nije tačan ili nije potpun.", "Одговор још није тачан или није потпун."),
    "Check every step of your work.": ("Provjeri svaki korak postupka.", "Провери сваки корак поступка."),

    # Questions after a mistake
    "What is b in this equation? What is −b?": (
        "Koliko je b u ovoj jednačini? A koliko je −b?", "Колико је b у овој једначини? А колико је −b?"),
    "What did you divide by? What is 2a here?": (
        "Kojim brojem dijeliš? Koliko je ovdje 2a?", "Којим бројем делиш? Колико је овде 2a?"),
    "Did you use D or √D in the formula?": (
        "Šta stoji u tvojoj formuli, D ili √D?", "Шта стоји у твојој формули, D или √D?"),
    "Write out 4ac using the values of a and c from the equation. What do you get?": (
        "Zapiši 4ac sa vrijednostima a i c iz jednačine. Koliko dobijaš?",
        "Запиши 4ac са вредностима a и c из једначине. Колико добијаш?"),
    "In b² − 4ac, which operation did you do first?": (
        "Kojom računskom operacijom počinješ u izrazu b² − 4ac?",
        "Којом рачунском операцијом почињеш у изразу b² − 4ac?"),
    "Multiply b by itself, with its sign. What do you get?": (
        "Pomnoži b samim sobom, zajedno sa znakom. Koliko dobijaš?",
        "Помножи b самим собом, заједно са знаком. Колико добијаш?"),
    "One of your values is a root. Substitute each value into the equation. Which one gives 0?": (
        "Jedan od tvojih brojeva jeste rješenje. Uvrsti oba u jednačinu. Za koji dobijaš 0?",
        "Један од твојих бројева јесте решење. Уврсти оба у једначину. За који добијаш 0?"),
    "Substitute each value into the equation. Does it give 0?": (
        "Uvrsti svaki broj u jednačinu. Da li dobijaš 0?", "Уврсти сваки број у једначину. Да ли добијаш 0?"),
    "Set each factor equal to 0. What does each one give?": (
        "Izjednači svaki činilac sa 0. Koliko je x u svakom slučaju?",
        "Изједначи сваки чинилац са 0. Колико је x у сваком случају?"),
    "That root works. Is there another distinct root?": (
        "To jeste rješenje. Postoji li još jedno?", "То јесте решење. Постоји ли још једно?"),

    # Hints, steps and worked solutions
    "Identify a, b and c with their signs. What does b² − 4ac tell you?": (
        "Odredi a, b i c zajedno sa znakom. Šta ti govori b² − 4ac?",
        "Одреди a, b и c заједно са знаком. Шта ти говори b² − 4ac?"),
    "Leave x² alone on one side. Which numbers have that square?": (
        "Neka na jednoj strani ostane samo x². Koji brojevi imaju taj kvadrat?",
        "Нека на једној страни остане само x². Који бројеви имају тај квадрат?"),
    "Take x out as a common factor. When is a product equal to 0?": (
        "Izvuci x ispred zagrade. Kada je proizvod jednak 0?",
        "Извуци x испред заграде. Када је производ једнак 0?"),
    "Discriminant": ("Diskriminanta", "Дискриминанта"),
    "Square root of D": ("Korijen iz D", "Корен из D"),
    "Denominator": ("Imenilac", "Именилац"),
    "Recheck b² − 4ac. Keep the sign of c.": (
        "Izračunaj ponovo b² − 4ac. Pazi na znak broja c.", "Израчунај поново b² − 4ac. Пази на знак броја c."),
    "Use the nonnegative square root. Square it to check.": (
        "Uzmi korijen koji nije negativan. Za provjeru ga kvadriraj.",
        "Узми корен који није негативан. За проверу га квадрирај."),
    "Double the coefficient of x².": ("Udvostruči koeficijent uz x².", "Удвостручи коефицијент уз x²."),
    "Two numbers have this square, one positive and one negative.": (
        "Taj kvadrat imaju dva broja, jedan pozitivan i jedan negativan.",
        "Тај квадрат имају два броја, један позитиван и један негативан."),
    "A product is 0 when one of its factors is 0.": (
        "Proizvod je 0 kada je bar jedan činilac 0.", "Производ је 0 када је бар један чинилац 0."),
    "D = 0, so there is one solution.": (
        "D = 0, pa postoji samo jedno (dvostruko) rješenje.",
        "D = 0, па постоји само једно (двоструко) решење."),

    # Slips with codes
    "Connect to the Wi-Fi": ("Poveži se na Wi-Fi", "Повежи се на Wi-Fi"),
    "Scan the code or open": ("Skeniraj kod ili otvori", "Скенирај код или отвори"),
    "If the page does not open, turn off mobile data.": (
        "Ako se stranica ne otvori, isključi mobilne podatke.",
        "Ако се страница не отвори, искључи мобилне податке."),
    "Slips with codes": ("Listići sa šiframa", "Листићи са шифрама"),
    "Wi-Fi name": ("Naziv Wi-Fi mreže", "Назив Wi-Fi мреже"),
    "Wi-Fi password": ("Lozinka za Wi-Fi", "Лозинка за Wi-Fi"),
    "password": ("lozinka", "лозинка"),
    "Print": ("Odštampaj", "Одштампај"),
    "The slips lead to {address}. The address can change with the network, so print them while this "
    "computer is on the Wi-Fi for the class.": (
        "Listići vode na {address}. Adresa se mijenja sa mrežom, pa ih štampaj dok je računar na onom "
        "Wi-Fi-ju koji ćeš koristiti na času.",
        "Листићи воде на {address}. Адреса се мења са мрежом, па их штампај док је рачунар на оном "
        "Wi-Fi-ју који ћеш користити на часу."),

    # Teacher: access and planning
    "Class trial": ("Proba u odjeljenju", "Проба у одељењу"),
    "Language": ("Jezik", "Језик"),
    "Enter the PIN shown on the teacher's computer.": (
        "Upiši PIN koji piše na nastavnikovom računaru.", "Упиши PIN који пише на наставниковом рачунару."),
    "Open": ("Otvori", "Отвори"),
    "Wrong PIN.": ("Pogrešan PIN.", "Погрешан PIN."),
    "New trial": ("Nova proba", "Нова проба"),
    "Number of codes": ("Broj šifara", "Број шифара"),
    "Equations for each learner": ("Broj jednačina po učeniku", "Број једначина по ученику"),
    "Language for learners": ("Jezik za učenike", "Језик за ученике"),
    "Create codes": ("Napravi šifre", "Направи шифре"),
    "Everyone gets the same kinds of equations with other numbers. The first five have whole solutions. "
    "The sixth has a double one, and the last two have a fraction.": (
        "Svi dobijaju iste vrste jednačina, ali s drugim brojevima. Prvih pet ima cijela rješenja. "
        "Šesta ima dvostruko rješenje, a posljednje dvije i razlomak.",
        "Сви добијају исте врсте једначина, али с другим бројевима. Првих пет има цела решења. "
        "Шеста има двоструко решење, а последње две и разломак."),
    "The app never asks for a name. Let each learner or pair draw a slip and keep no list of who got which.": (
        "Aplikacija nikad ne traži ime. Neka svaki učenik ili par izvuče listić, a spisak ko je šta dobio ne vodi.",
        "Апликација никад не тражи име. Нека сваки ученик или пар извуче листић, а списак ко је шта добио не води."),
    "A new trial closes the current one. Its answers stay saved. Continue?": (
        "Nova proba završava trenutnu. Njeni odgovori ostaju sačuvani. Nastaviti?",
        "Нова проба завршава тренутну. Њени одговори остају сачувани. Наставити?"),

    # Teacher: connecting phones
    "Phones open this address": ("Telefoni otvaraju ovu adresu", "Телефони отварају ову адресу"),
    "Address": ("Adresa", "Адреса"),
    "Connect the phones to the same network as this computer, for example the Wi-Fi of the same router.": (
        "Telefoni moraju biti na istoj mreži kao ovaj računar, na primjer na Wi-Fi-ju istog rutera.",
        "Телефони морају бити на истој мрежи као овај рачунар, на пример на Wi-Fi-ју истог рутера."),
    "Learners scan their slip, or this code and type their four digits.": (
        "Učenik skenira svoj listić, ili ovaj kod pa upiše svoje četiri cifre.",
        "Ученик скенира свој листић, или овај код па упише своје четири цифре."),
    "If the page does not open on one phone, turn off its mobile data. If it opens on none, set this network "
    "to Private in Windows, allow Python through the firewall or choose another address.": (
        "Ako se stranica ne otvori na jednom telefonu, isključi mu mobilne podatke. Ako se ne otvori ni na "
        "jednom, u Windowsu označi ovu mrežu kao privatnu, dozvoli Python u zaštitnom zidu ili izaberi drugu adresu.",
        "Ако се страница не отвори на једном телефону, искључи му мобилне податке. Ако се не отвори ни на "
        "једном, у Windows-у означи ову мрежу као приватну, дозволи Python у заштитном зиду или изабери другу адресу."),
    "This computer is not on a network. Connect it to the Wi-Fi for the class and reload the page.": (
        "Računar nije na mreži. Poveži ga na Wi-Fi za čas i osvježi stranicu.",
        "Рачунар није на мрежи. Повежи га на Wi-Fi за час и освежи страницу."),
    "Print slips with codes": ("Odštampaj listiće sa šiframa", "Одштампај листиће са шифрама"),
    "Open large for a projector": ("Otvori uvećano za projektor", "Отвори увећано за пројектор"),
    "This page on another device": ("Ova strana na drugom uređaju", "Ова страна на другом уређају"),
    "Open {address} there and enter the PIN {pin}. Keep the PIN away from the projector.": (
        "Tamo otvori {address} i upiši PIN {pin}. PIN ne prikazuj na projektoru.",
        "Тамо отвори {address} и упиши PIN {pin}. PIN не приказуј на пројектору."),
    "Close the trial": ("Završi probu", "Заврши пробу"),
    "Open again": ("Otvori ponovo", "Отвори поново"),
    "Close the trial? Learners will no longer be able to answer. You can open it again.": (
        "Završiti probu? Učenici više neće moći da odgovaraju. Možeš je ponovo otvoriti.",
        "Завршити пробу? Ученици више неће моћи да одговарају. Можеш је поново отворити."),

    # Teacher: progress
    "Progress": ("Napredak", "Напредак"),
    "Question": ("Zadatak", "Задатак"),
    "Solved": ("Riješeno", "Решено"),
    "Independent¹": ("Samostalno¹", "Самостално¹"),
    "Attempts": ("Pokušaji", "Покушаји"),
    "Hints": ("Pomoć", "Помоћ"),
    "Solutions seen": ("Viđena rješenja", "Виђена решења"),
    "Last entry": ("Zadnji unos", "Задњи унос"),
    "Next step": ("Sljedeći korak", "Следећи корак"),
    "¹ Correct on the first try without a hint or a checked step.": (
        "¹ Tačno iz prvog pokušaja, bez pomoći i bez provjere koraka.",
        "¹ Тачно из првог покушаја, без помоћи и без провере корака."),
    "now": ("sada", "сада"),
    "{n} min ago": ("prije {n} min", "пре {n} мин"),
    "Not started": ("Još bez unosa", "Још без уноса"),
    "In progress": ("U toku", "У току"),
    "Targeted support": ("Treba pomoć", "Треба помоћ"),
    "Independent": ("Samostalno", "Самостално"),
    "Consolidate": ("Utvrditi", "Утврдити"),
    "Check the sign of −b": ("Provjeriti znak broja −b", "Проверити знак броја −b"),
    "Check division by 2a": ("Provjeriti dijeljenje sa 2a", "Проверити дељење са 2a"),
    "Check the step from D to √D": ("Provjeriti prelaz sa D na √D", "Проверити прелаз са D на √D"),
    "Check the sign of 4ac": ("Provjeriti znak izraza 4ac", "Проверити знак израза 4ac"),
    "Check the order of operations": ("Provjeriti redoslijed operacija", "Проверити редослед операција"),
    "Check the value of b²": ("Provjeriti vrijednost b²", "Проверити вредност b²"),
    "Practise checking by substitution": ("Vježbati provjeru uvrštavanjem", "Вежбати проверу уврштавањем"),
    "Practise finding both roots": ("Vježbati nalaženje oba rješenja", "Вежбати налажење оба решења"),

    # Teacher: mistakes
    "After a mistake": ("Poslije greške", "После грешке"),
    "After a question about the mistake: {fixed} of {all} corrected in the next answer, without other help.": (
        "Poslije pitanja o grešci: {fixed} od {all} ispravljeno u sljedećem odgovoru, bez druge pomoći.",
        "После питања о грешци: {fixed} од {all} исправљено у следећем одговору, без друге помоћи."),
    "After the general advice to substitute: {fixed} of {all}.": (
        "Poslije opšte upute da uvrsti broj: {fixed} od {all}.",
        "После општег упутства да уврсти број: {fixed} од {all}."),
    "Possible slips, by number of learners": ("Moguće greške, po broju učenika", "Могуће грешке, по броју ученика"),
    "sign of −b": ("znak broja −b", "знак броја −b"),
    "division by 2a": ("dijeljenje sa 2a", "дељење са 2a"),
    "D instead of √D": ("D umjesto √D", "D уместо √D"),
    "sign of 4ac": ("znak izraza 4ac", "знак израза 4ac"),
    "order of operations": ("redoslijed operacija", "редослед операција"),
    "value of b²": ("vrijednost b²", "вредност b²"),
    "one value wrong": ("jedan broj pogrešan", "један број погрешан"),
    "one solution missing": ("nedostaje jedno rješenje", "недостаје једно решење"),

    # Teacher: answers
    "Answers for code {code}": ("Odgovori za šifru {code}", "Одговори за шифру {code}"),
    "No answers yet.": ("Još nema odgovora.", "Још нема одговора."),
    "Time": ("Vrijeme", "Време"),
    "Equation": ("Jednačina", "Једначина"),
    "Entry": ("Unos", "Унос"),
    "Result": ("Ishod", "Исход"),
    "Shown to the learner": ("Učenik je vidio", "Ученик је видео"),
    "Possible cause": ("Mogući uzrok", "Могући узрок"),
    "similar": ("slična", "слична"),
    "Correct": ("Tačno", "Тачно"),
    "Not yet": ("Netačno", "Нетачно"),
    "One solution found": ("Nađeno jedno rješenje", "Нађено једно решење"),
    "Step correct": ("Korak tačan", "Корак тачан"),
    "Step not yet": ("Korak netačan", "Корак нетачан"),
    "Hint opened": ("Otvorena pomoć", "Отворена помоћ"),
    "Solution opened": ("Otvoreno rješenje", "Отворено решење"),
    "Newest first. A possible cause is a hypothesis. Ask the learner to show the step.": (
        "Najnovije je na vrhu. Mogući uzrok je pretpostavka. Zatraži da učenik pokaže korak.",
        "Најновије је на врху. Могући узрок је претпоставка. Затражи да ученик покаже корак."),

    # Teacher: all trials
    "All trials": ("Sve probe", "Све пробе"),
    "Created": ("Napravljena", "Направљена"),
    "Codes": ("Šifre", "Шифре"),
    "Equations": ("Jednačine", "Једначине"),
    "Status": ("Stanje", "Стање"),
    "open": ("otvorena", "отворена"),
    "closed": ("završena", "завршена"),
    "Show": ("Prikaži", "Прикажи"),
    "Export all answers (CSV)": ("Preuzmi sve odgovore (CSV)", "Преузми све одговоре (CSV)"),
    "Delete this trial and all its answers? This cannot be undone.": (
        "Obrisati ovu probu i sve njene odgovore? To se ne može vratiti.",
        "Обрисати ову пробу и све њене одговоре? То се не може вратити."),
    "This trial does not exist.": ("Ova proba ne postoji.", "Ова проба не постоји."),
}


def dictionary(lang):
    """All texts for one language. The pages fall back to English."""
    if lang == LANGUAGES[0]:
        return {}
    column = LANGUAGES.index(lang) - 1
    return {english: pair[column] for english, pair in WORDS.items()}
