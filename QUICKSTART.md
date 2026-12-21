# Terma MOA Blue v Home Assistantu

## Aktualizace stávající instalace

1. Vytvořte zálohu Home Assistantu. Před restartem vypněte regulaci a ověřte, že všechny tyče přestaly topit.
2. V [HACS](https://my.home-assistant.io/redirect/hacs_repository/?owner=johnfromul&repository=terma_moa_blue&category=integration) vyhledejte **Terma MOA Blue** a aktualizujte integraci. Pokud jste ji instalovali ručně, stáhněte ji přes HACS do stejné instalace HA.
3. Restartujte Home Assistant Core a obnovte stránku nebo znovu otevřete mobilní aplikaci. Tyče ponechte spárované. ID entit se nemění. Zkontrolujte jen případné šablony, které porovnávají přímo zobrazovaný název.
4. Jestli už používáte kartu `custom:terma-moa-thermostat`, zůstane vám její nastavení. Starší ukázková karta `custom:koupelna-thermostat-card` se sama nenahradí. Před přechodem na novou kartu pozastavte původní automatizace, které regulují stejné tyče.
5. Po restartu zkontrolujte stav skupiny. Integrace se pokusí vypnout tyče, které dříve řídila. Regulaci znovu spusťte vědomě.

## První instalace a párování

1. V HACS stáhněte integraci **Terma MOA Blue** a restartujte Home Assistant Core. V HA musí být dostupný místní Bluetooth adaptér systému Linux se službou BlueZ a přístupem k systémové sběrnici D-Bus. Samotná vzdálená Bluetooth proxy k párování nestačí.
2. V **Nastavení → Zařízení a služby → Přidat integraci** vyberte **Terma MOA Blue**. Můžete také potvrdit automaticky objevenou tyč. Další tyč přidáte z detailu již nainstalované integrace přidáním další položky.
3. Odpojte mobilní aplikaci výrobce. Vyberte tyč podle názvu a Bluetooth adresy. Pokud ještě není spárovaná, podržte na ní tlačítko teploty přibližně pět sekund, dokud nezačne blikat modrá kontrolka. Ihned potvrďte v HA.
4. Integrace sama předá PIN vybrané tyči a ověří spojení načtením teplot a provozního režimu. Kontrola může trvat přes minutu. Terminál ani aplikaci nRF nepotřebujete. Již spárovanou tyč stačí v průvodci potvrdit.

## Termostat na nástěnce

Integrace načte kartu automaticky. Po obnovení stránky zvolte **Upravit nástěnku → Přidat kartu → Terma MOA Blue · Termostat**. V editoru změňte název, zaškrtněte tyče a případně vyberte pokojové čidlo. Uložení karty topení nespouští. Není třeba kopírovat soubory do `www` ani vytvářet pomocníky nebo automatizace.

V části **Topné tyče** můžete pod každou vybranou tyčí vyplnit **Název tyče (volitelné)**, například „Dveře“ nebo „Balkon“. Změnu uložte. Vlastní názvy platí jen pro tuto kartu. Názvy a ID entit v Home Assistantu ani automatizace se nezmění. Vymazáním textu obnovíte výchozí název.

| Ovládání | Funkce |
| --- | --- |
| **Vypnout** | Ukončí regulaci a požádá o vypnutí celé skupiny. Ověřte potvrzení u každé tyče. |
| **Auto** | Vyžaduje pokojové čidlo. Při cíli 24 °C a hysterezi 1 °C zapne pod 23 °C a vypne při dosažení 24 °C. |
| **Ručně** | Udržuje teplotu tyčí nezávisle na čidle. Nemá časovač. |
| **Kruhový jezdec** | Mění teplotu tyčí od 30 do 60 °C. Číslo v jezdci ukazuje jejich cíl. Oranžový střed se rozsvítí, když alespoň jedna tyč hlásí zapnuté vytápění. |
| **− / +** | S čidlem v režimu Auto nebo Vypnuto mění cíl místnosti od 15 do 30 °C po půl stupni. V ručním režimu nebo bez čidla mění cíl tyčí. |
| **Nastavení** | Upravíte teplotu tyčí a s čidlem také hysterezi od 0,1 do 5 °C. Karta vypočítá hranice zapnutí a vypnutí. |

![Příklad společného termostatu](docs/thermostat.png)

Čtyři tyče můžete ovládat samostatně, společně nebo třeba ve skupinách 3 + 1. Každá skupina může mít vlastní čidlo, teploty a hysterezi. Před změnou skupiny, čidla nebo odebráním karty vypněte původní regulaci. Jedna tyč nemůže být současně ve dvou aktivních skupinách.

Regulace běží na serveru i po zavření aplikace. Integrace vyřizuje požadavky Bluetooth postupně s odstupem alespoň pěti sekund mezi relacemi. Prodlevy už nemusíte přidávat do automatizací. Hodnoty se pravidelně načítají každých pět až šest minut.

Při chybě čidla nebo údaji starším než 30 minut se Auto pokusí skupinu vypnout. Po obnovení měření znovu zvolte Auto. **Pokud se vypnutí nepotvrdí, zkontrolujte tyče přímo.** Při výpadku Bluetooth nebo HA může topení zůstat zapnuté.

Karta i editor podporují osm jazyků. Při odlišných jazycích serveru a profilu používají angličtinu. Jazyk systémových dialogů řídí HA.

[Ukázky akcí a konfigurace](EXAMPLES.md) · [Řešení problémů s párováním](PAIRING_GUIDE.md) · [Přehled změn](CHANGELOG.md)
