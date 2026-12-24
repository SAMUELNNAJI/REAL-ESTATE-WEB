"""
Management command: python manage.py seed_data

Seeds demo properties and blog posts. Safe to run multiple times —
it only creates records that don't already exist (matched by title/slug).
"""

from django.core.management.base import BaseCommand
from homebuyer.models import BlogPost, Property


PROPERTIES = [
    # ── Villas (house) ──────────────────────────────────────────────────────
    {
        "title": "Rumuola Garden Villa",
        "address": "14 Orchid Close, Rumuola",
        "location": "Rumuola, Port Harcourt",
        "property_type": "house",
        "listing_type": "sale",
        "status": "available",
        "price": 185_000_000,
        "bedrooms": 5,
        "bathrooms": 4,
        "area_sqm": 420,
        "featured": True,
        "description": (
            "A generous five-bedroom villa on a quiet close in Rumuola. "
            "The ground floor opens to a wide entertaining terrace and landscaped garden. "
            "Three en-suite bedrooms upstairs, a family lounge, and a double garage. "
            "24-hour security estate. Boys' quarters included."
        ),
    },
    {
        "title": "Old GRA Heritage Home",
        "address": "7 Aggrey Road, Old GRA",
        "location": "Old GRA, Port Harcourt",
        "property_type": "house",
        "listing_type": "sale",
        "status": "available",
        "price": 320_000_000,
        "bedrooms": 6,
        "bathrooms": 5,
        "area_sqm": 580,
        "featured": True,
        "description": (
            "One of Old GRA's most distinctive addresses. This six-bedroom colonial-style "
            "home sits on a full plot with mature trees, a swimming pool, and a fully "
            "detached boys' quarters. The main house has been tastefully modernised while "
            "retaining its original proportions and ceiling heights."
        ),
    },
    {
        "title": "Woji New-Build Villa",
        "address": "22 Palm Avenue, Woji",
        "location": "Woji, Port Harcourt",
        "property_type": "house",
        "listing_type": "sale",
        "status": "available",
        "price": 145_000_000,
        "bedrooms": 4,
        "bathrooms": 3,
        "area_sqm": 310,
        "featured": False,
        "description": (
            "A crisp new-build on a 650 sqm plot in one of Woji's growing residential "
            "streets. Open-plan kitchen and dining, four bedrooms all en-suite, rooftop "
            "terrace, and a smart security system. Close to good schools and arterial roads."
        ),
    },
    {
        "title": "GRA Phase 2 Corner Villa",
        "address": "3 Ikwerre Road, GRA Phase 2",
        "location": "GRA Phase 2, Port Harcourt",
        "property_type": "house",
        "listing_type": "rent",
        "status": "available",
        "price": 18_000_000,
        "bedrooms": 5,
        "bathrooms": 4,
        "area_sqm": 390,
        "featured": False,
        "description": (
            "Corner-plot villa in the heart of GRA Phase 2. Available for annual tenancy. "
            "Five bedrooms, a large eat-in kitchen, covered driveway for four vehicles, "
            "and a manicured garden. The estate has round-the-clock security and steady power supply."
        ),
    },
    {
        "title": "D-Line Family Home",
        "address": "11 Birabi Street, D-Line",
        "location": "D-Line, Port Harcourt",
        "property_type": "house",
        "listing_type": "sale",
        "status": "available",
        "price": 98_000_000,
        "bedrooms": 4,
        "bathrooms": 3,
        "area_sqm": 265,
        "featured": False,
        "description": (
            "Well-maintained four-bedroom detached house in a quiet D-Line residential "
            "pocket. Spacious living and dining rooms, a modern kitchen, and a rear "
            "courtyard. Close to the D-Line market and major arterial routes."
        ),
    },
    # ── Apartments (penthouses) ──────────────────────────────────────────────
    {
        "title": "Platinum Heights Penthouse",
        "address": "Floor 12, Platinum Towers, Peter Odili Road",
        "location": "Peter Odili Road, Port Harcourt",
        "property_type": "apartment",
        "listing_type": "sale",
        "status": "available",
        "price": 275_000_000,
        "bedrooms": 4,
        "bathrooms": 4,
        "area_sqm": 350,
        "featured": True,
        "description": (
            "Full-floor penthouse in Port Harcourt's most prestigious residential tower. "
            "Floor-to-ceiling glazing frames panoramic city and waterway views. "
            "Four en-suite bedrooms, a private rooftop terrace, chef's kitchen, and "
            "two reserved underground parking spaces. Concierge and gym on site."
        ),
    },
    {
        "title": "GRA Executive Apartment",
        "address": "Block B, Kingsway Court, GRA Phase 3",
        "location": "GRA Phase 3, Port Harcourt",
        "property_type": "apartment",
        "listing_type": "rent",
        "status": "available",
        "price": 9_500_000,
        "bedrooms": 3,
        "bathrooms": 3,
        "area_sqm": 185,
        "featured": False,
        "description": (
            "Fully serviced three-bedroom apartment in a prestigious GRA Phase 3 court. "
            "Available furnished or unfurnished. All rooms en-suite, modern fittings "
            "throughout, constant power supply, and 24-hour security. "
            "Ideal for expats and senior executives."
        ),
    },
    {
        "title": "Rumuola Sky Apartment",
        "address": "Floor 8, Skyline Residences, Rumuola",
        "location": "Rumuola, Port Harcourt",
        "property_type": "apartment",
        "listing_type": "sale",
        "status": "available",
        "price": 72_000_000,
        "bedrooms": 2,
        "bathrooms": 2,
        "area_sqm": 115,
        "featured": False,
        "description": (
            "High-floor two-bedroom apartment with unobstructed eastern city views. "
            "Open-plan living and dining, fitted kitchen, two en-suite bedrooms, and "
            "a private balcony. Building amenities include a gym, rooftop lounge, "
            "and underground parking."
        ),
    },
    # ── Land (estates) ──────────────────────────────────────────────────────
    {
        "title": "Ozuoba Estate Plot",
        "address": "Plot 44, Norvel Gardens, Ozuoba",
        "location": "Ozuoba, Port Harcourt",
        "property_type": "land",
        "listing_type": "sale",
        "status": "available",
        "price": 28_000_000,
        "bedrooms": 0,
        "bathrooms": 0,
        "area_sqm": 650,
        "featured": False,
        "description": (
            "Full 650 sqm residential plot in the fast-growing Ozuoba corridor. "
            "Survey and C-of-O documents available. Part of a gated layout with "
            "road access, drainage, and perimeter fencing already completed. "
            "Flexible payment plans available on request."
        ),
    },
    {
        "title": "Eleme Corner Estate Land",
        "address": "Corner Plot, Aleto Layout, Eleme",
        "location": "Eleme, Rivers State",
        "property_type": "land",
        "listing_type": "sale",
        "status": "available",
        "price": 14_500_000,
        "bedrooms": 0,
        "bathrooms": 0,
        "area_sqm": 900,
        "featured": False,
        "description": (
            "Large 900 sqm corner plot in Aleto Layout, Eleme. Suitable for a private "
            "residence or small commercial development. Good road access, dry land, "
            "and clear title documentation. Survey plan and registered deed available."
        ),
    },
    # ── Commercial (modern) ─────────────────────────────────────────────────
    {
        "title": "Trans Amadi Office Complex",
        "address": "14 Aba Road, Trans Amadi",
        "location": "Trans Amadi, Port Harcourt",
        "property_type": "commercial",
        "listing_type": "rent",
        "status": "available",
        "price": 24_000_000,
        "bedrooms": 0,
        "bathrooms": 4,
        "area_sqm": 480,
        "featured": False,
        "description": (
            "Standalone commercial building on a prominent Aba Road frontage. "
            "Currently fitted as open-plan offices across two floors with four "
            "restrooms, a server room, and a car park for 20 vehicles. "
            "Ideal for a corporate headquarters or professional services firm."
        ),
    },
    {
        "title": "Rumuola Modern Showroom",
        "address": "Block C, Rumuola Business Park",
        "location": "Rumuola, Port Harcourt",
        "property_type": "commercial",
        "listing_type": "rent",
        "status": "available",
        "price": 11_000_000,
        "bedrooms": 0,
        "bathrooms": 2,
        "area_sqm": 220,
        "featured": False,
        "description": (
            "Ground-floor corner unit in a modern business park with high footfall. "
            "High ceilings, full-height glazed frontage, and a private rear office. "
            "Constant power, fibre internet ready, and ample shared parking. "
            "Suited to automotive, interior design, or luxury retail."
        ),
    },
]


BLOG_POSTS = [
    {
        "title": "Seven details worth noticing at your next viewing",
        "category": "HOME NOTES",
        "read_time_minutes": 7,
        "author_name": "Norvel Local Team",
        "excerpt": (
            "A considered checklist for looking beyond the first impression "
            "and asking better questions at every property you visit."
        ),
        "featured": True,
        "published": True,
        "content": """
When you step into a property for the first time, the brain does something unhelpful: it settles on a feeling before it has gathered the facts. The light is good, the kitchen smells of fresh paint, and suddenly you are mentally moving in furniture. That feeling is not wrong — but it is incomplete.

Here are seven things worth slowing down to notice, every time.

**1. Which way does the main living space face?**

Orientation shapes the quality of light at every hour of the day. A south-facing sitting room catches afternoon sun through the year. A north-facing one may feel cool and dim no matter how well it is decorated. Stand near the largest window and notice: is the sun coming in now, or would it be in an hour? Ask the agent which direction the garden faces before you arrive, not after.

**2. How does the building smell when you first open the door?**

Your nose adjusts within seconds, so pay attention to the first three. A faint damp smell near ground-floor walls or at a staircase base can mean rising moisture that has been cosmetically covered. A very strong air-freshener or candle in a specific corner is sometimes a signal too. It is not evidence of anything on its own, but it is worth asking what is behind the paint in that area.

**3. Open every tap and flush every toilet.**

Water pressure is one of the most common sources of disappointment after a move. Run the kitchen tap at full pressure, test the shower in the main bathroom, and flush the toilet furthest from the mains connection. Weak pressure in a third-floor apartment could mean a low-capacity header tank. Ask whether the building is connected to public mains, a borehole, or a shared tank — and when it was last serviced.

**4. Stand in the room furthest from the entrance and listen.**

Silence tells you a great deal about insulation, neighbouring buildings, and the nature of the street outside. A busy road that feels quiet from the front room may be audible from the master bedroom at the back. Close your eyes for 30 seconds. What do you hear? Traffic, generators from a neighbour, an air-conditioning unit mounted on a shared wall, children from an adjacent school?

**5. Look at the ceiling in every bathroom.**

This is where water damage shows up first. Discolouration, faint tide-marks, or patches of newer paint in a bathroom or kitchen ceiling almost always indicate a leak from the floor above — resolved or ongoing. If the property is on a middle floor, ask to look at the bathroom directly above. If you cannot, factor a plumbing inspection into your due diligence.

**6. Count the electrical sockets in the kitchen and bedrooms.**

It sounds mundane but it shapes daily life immediately. Modern households run phones, laptops, kettles, air fryers, televisions, and air conditioners simultaneously. A kitchen with two sockets was built for a different era. Extension leads overloaded from a single outlet are a fire risk. This is also a quick way to gauge the age of the electrical system — a mix of old three-pin round and new flat-pin sockets often means a partial rewire that may need completing.

**7. Walk the boundary of the plot and find the gates.**

For detached and semi-detached properties, the boundary matters enormously. Where does it begin? Does it include that strip of land beside the garage, or does it belong to the road? Is the perimeter fence the responsibility of this owner or a shared obligation? Find every pedestrian gate and test the latch. A rear access that feels like a security risk now will not improve once you are living there. If there is a boys' quarters, walk through it and check the utilities are independent.

**A final note**

The best viewings are the ones where you have read the floor plan before you arrive, written down three questions, and given yourself enough time to make a second circuit of the property alone. First impressions matter — but they are the beginning of the conversation, not the end.

If you would like a Norvel agent to accompany you on a viewing and prompt these questions in real time, get in touch and we will arrange it.
""".strip(),
    },
    {
        "title": "Old GRA, Woji, or GRA Phase 2: which neighbourhood fits your life?",
        "category": "LOCAL GUIDE",
        "read_time_minutes": 8,
        "author_name": "Norvel Local Team",
        "excerpt": (
            "A plain-language comparison of Port Harcourt's three most requested "
            "residential areas — what each one offers, what it costs, and who tends to love it."
        ),
        "featured": False,
        "published": True,
        "content": """
Port Harcourt has no shortage of addresses to choose from, but three neighbourhoods come up in almost every conversation with a buyer or tenant who wants the best of what the city has to offer: Old GRA, Woji, and GRA Phase 2. They are not interchangeable. Each has a character, a price range, and a kind of daily life that suits a particular household better than another.

Here is what we have learned from helping families find homes in all three.

**Old GRA: the city's most established address**

Old GRA was laid out in the colonial era and it still carries that sense of deliberate planning. The streets are wide, the trees are old, and the plots are generous — most are a minimum of half a plot (roughly 450 sqm), and many are considerably larger. The housing stock is older, which means you are more likely to be buying or renting a property that needs updating rather than a new-build. But what you get in return is space, proportionality, and the kind of leafy quiet that is genuinely hard to find close to a city centre.

Property values in Old GRA are among the highest in Port Harcourt. A detached four-bedroom house might begin at ₦120 million and rise significantly depending on plot size, condition, and proximity to Aggrey Road. Annual rents for good properties sit between ₦12 million and ₦22 million for a family home.

Old GRA suits: established families, executives on expatriate packages, buyers who value location over newness, and anyone who plans to invest in a renovation.

**GRA Phase 2: the professional's choice**

GRA Phase 2 sits adjacent to Old GRA but has a different character. It was developed later and contains a mixture of older homes, mid-2000s builds, and more recent constructions. The streets are well maintained and the neighbourhood is considered one of the city's most secure. It is particularly popular with professionals, diplomatic staff, and families who want good road connections to the central business district.

The mix of property types in GRA Phase 2 is broader than Old GRA: you will find apartment blocks alongside detached houses, which makes the entry point more accessible. A three-bedroom apartment in a well-serviced block might rent for ₦7 million to ₦10 million annually. Detached family homes for sale range from around ₦90 million upwards.

GRA Phase 2 suits: professionals and young families who want a secure, well-connected address at a slightly lower price point than Old GRA; tenants who want serviced apartments with shared facilities.

**Woji: the city's most dynamic residential market**

Woji is the neighbourhood that buyers in their thirties and forties mention most often now. Ten years ago it was still largely undeveloped. Today it is one of the fastest-growing residential corridors in Rivers State, with a constant supply of new-build duplexes, terrace houses, and gated mini-estates.

The appeal is straightforward: you get modern construction, contemporary fittings, and good security at a price that is typically 30 to 40 percent lower than an equivalent specification in GRA. A four-bedroom new-build duplex in Woji sits between ₦70 million and ₦120 million. Annual rents for a three-bedroom in a good estate are in the ₦5 million to ₦9 million range.

The trade-off is that Woji lacks the tree cover and established street character of the GRA areas. The roads are still being upgraded in parts, and some newer developments sit on plots where drainage infrastructure is still catching up with construction. Working with an agent who knows the specific streets matters here more than anywhere else.

Woji suits: buyers who want new construction and modern finishes; families who prioritise school access and community facilities; investors looking for strong rental yield in a growing market.

**How to decide**

The question we always ask is: what will your day look like in three years' time? If the answer involves a school run, working from home, and entertaining at weekends — the character of the neighbourhood matters as much as the price. If you need fast access to the central business district or the airport, the road routes from each area are very different.

If you would like to visit all three neighbourhoods on the same day and talk through the specifics of your situation with a local agent, that is exactly what we are here for. Contact us and we will put together a shortlist.
""".strip(),
    },
    {
        "title": "What 'C of O' actually means and why it matters before you buy",
        "category": "BUYING GUIDE",
        "read_time_minutes": 6,
        "author_name": "Norvel Local Team",
        "excerpt": (
            "The Certificate of Occupancy is the most important document in a Nigerian "
            "property transaction. Here is what it confirms, what to do if a property does not have one, "
            "and when it is acceptable to proceed without it."
        ),
        "featured": False,
        "published": True,
        "content": """
If you have spent any time looking at property in Nigeria, you will have encountered the phrase 'C of O' — Certificate of Occupancy. It comes up in almost every listing description and it is usually the first thing a serious buyer asks about. But what does it actually confirm, and how worried should you be when a property does not have one?

**What a Certificate of Occupancy is**

Under the Land Use Act of 1978, all land in Nigeria is vested in the state governor. No individual or company owns land outright — they hold a right of occupancy that is granted and evidenced by the government. A Certificate of Occupancy (C of O) is the document that formally records that right. It identifies the holder, the location and dimensions of the land, the purpose for which it may be used, and the duration of the grant (typically 99 years).

When you buy a property with a C of O, you are acquiring the unexpired portion of that right, and the governor's consent is required to transfer it to your name. This consent process — the Governor's Consent — is the legal completion of the transaction.

**Why it matters**

A property with a registered C of O in the seller's name is the most straightforward transaction you can do in Nigeria. The title is documented, the boundaries are recorded, and the process for transferring the right to you is established. Banks will lend against it. Courts will recognise it. It is the strongest form of land title available.

Without it, you are relying on a chain of lesser documents — a Deed of Assignment, a survey plan, a purchase receipt, perhaps an allocation letter — that can be challenged more easily in court and are significantly harder to use as collateral for a loan.

**What to do when a property does not have a C of O**

This is not automatically a reason to walk away. Many properties in Rivers State — including some in the most established neighbourhoods — are transacted on the basis of a registered Deed of Assignment or a Governor's consent that was never formalised into a full C of O. The question is whether the chain of title is clean, whether the land has been surveyed and registered, and whether there are any encumbrances or family disputes in the history.

What you should do:
- Instruct a property lawyer (not the seller's lawyer) to conduct a full title search at the lands registry.
- Confirm that the survey plan is registered and that the beacons match the physical boundaries of the land.
- Ask for all historical documents: original allocation, previous deeds of assignment going back as far as available, receipts of purchase.
- Check for any existing mortgages, liens, or caveats on the title.

**When proceeding without a C of O is acceptable**

In some parts of Rivers State — particularly in areas being absorbed into the metropolitan area — formal C of O registration is in arrears with actual development. It is common to transact on a Deed of Assignment from a registered estate developer, with the expectation that the C of O will be processed after construction. If the developer is established and the estate layout has been approved by the relevant authority, this is a manageable risk — but it must be priced into your offer.

**The governor's consent**

One thing many buyers overlook: even when a property has a C of O, the transfer of title is not complete until the Governor's Consent has been obtained and endorsed. The consent process takes time and involves a stamp duty fee and a registration fee calculated on the value of the transaction. Your lawyer should handle this, but make sure it is included in your transaction timeline and budget.

If you are unsure about the title position on a specific property you are considering, our team can refer you to a qualified property solicitor and walk through the documentation with you before you proceed. Title due diligence is not a stage to skip.
""".strip(),
    },
    {
        "title": "How to budget for buying a home in Port Harcourt",
        "category": "BUYING GUIDE",
        "read_time_minutes": 7,
        "author_name": "Norvel Local Team",
        "excerpt": (
            "The purchase price is only one line on the spreadsheet. "
            "Here is a full breakdown of the costs that come with buying property in Rivers State."
        ),
        "featured": False,
        "published": True,
        "content": """
Most first-time buyers focus on the headline price when they begin their search. That is a reasonable starting point, but the transaction costs of buying property in Nigeria can add 10 to 20 percent to your outlay if you are not expecting them. Here is a complete picture of what to budget for.

**Agency fee**

In Port Harcourt, the buyer's agency fee is typically 5 percent of the agreed purchase price, paid to the selling agent. Some agencies charge 10 percent — make sure you understand the fee structure before you instruct anyone. At Norvel, our fees are discussed openly at the start of every conversation.

**Legal fees**

You need your own lawyer, independent of the seller's. A property solicitor in Port Harcourt will typically charge between 1.5 and 5 percent of the purchase price depending on the complexity of the title and the work involved. For a property with a clean C of O and a simple chain, 2 percent is a reasonable working estimate.

**Stamp duty**

Stamp duty is charged on the Deed of Assignment at a rate set by the federal government. The current rate is 0.75 percent of the transaction value for residential property. Your solicitor will advise on the precise calculation for your transaction.

**Governor's Consent**

Transferring a right of occupancy from the seller's name to yours requires the formal consent of the state governor. This is processed at the Rivers State Land Registry and involves a consent fee (typically 1.5 to 3 percent of the assessed value of the property) plus registration fees and administrative costs. The process can take several months; your solicitor should track it.

**Survey and valuation fees**

If the property has not been recently surveyed, you should commission an independent survey. For a standard urban plot in Port Harcourt, expect to pay between ₦150,000 and ₦400,000 for a licensed surveyor. If you are financing through a mortgage, the lender will require an independent valuation — budget ₦100,000 to ₦250,000 for this.

**Structural survey (if applicable)**

For any property that is more than a few years old, an independent structural survey is worth the cost. This is separate from a valuation — a chartered structural engineer will inspect the foundations, roof, walls, electrical and plumbing systems, and report on defects and estimated remediation costs. Budget ₦200,000 to ₦500,000 depending on the size and complexity of the property.

**Moving costs**

Often overlooked until the last week. A professional removal company in Port Harcourt will charge between ₦80,000 and ₦400,000 depending on the volume of belongings and the distance of the move. For a large house-to-house move with packing, budget toward the upper end.

**A worked example**

For a four-bedroom house purchased at ₦120 million:

- Agency fee (5%): ₦6,000,000
- Legal fees (2%): ₦2,400,000
- Stamp duty (0.75%): ₦900,000
- Governor's Consent (2%): ₦2,400,000
- Survey and valuation: ₦400,000
- Structural survey: ₦350,000
- Miscellaneous/moving: ₦250,000

**Total transaction costs: approximately ₦12.7 million**
**Total outlay: approximately ₦132.7 million**

The actual figures will vary, but this gives you a realistic planning number. We recommend building a 15 percent buffer above the purchase price into your budget from the start.

If you would like to talk through the numbers for a specific property you are considering, our team is happy to run through the full cost picture with you before you commit to anything.
""".strip(),
    },
    {
        "title": "Five things that actually affect property value in Port Harcourt",
        "category": "MARKET INSIGHT",
        "read_time_minutes": 5,
        "author_name": "Norvel Local Team",
        "excerpt": (
            "Beyond location and bedrooms, these are the factors our agents see "
            "move the needle on price — and on how quickly a property sells."
        ),
        "featured": False,
        "published": True,
        "content": """
Everyone knows that location matters. But in Port Harcourt, where two streets in the same neighbourhood can sell at very different prices, location is just the beginning of the picture. Here are five factors that our agents see consistently affecting value — both up and down.

**1. Power infrastructure**

In a city where public power supply remains unreliable, a property's independent electricity infrastructure has a direct and measurable effect on its value. A well-maintained inverter system with good battery capacity will add to a property's appeal. A solar installation that fully offsets daytime consumption adds more. A property that depends entirely on a diesel generator — with the ongoing cost and noise that entails — is less attractive than a comparable one with a hybrid or solar backup.

When we price a property for sale, we always ask: what is the monthly electricity cost, and how is power provided? Buyers ask this question too, often before they ask about the number of bathrooms.

**2. Access road condition and drainage**

The quality of the road leading to a property affects both daily convenience and the property's flood risk. A house on a well-surfaced road with functioning drainage channels will hold its value better through rainy season than a comparable house on an unmade track that floods in heavy rain. This is not always visible in photographs. It is one of the main reasons we accompany every serious buyer to a physical viewing rather than relying on a virtual tour alone.

**3. Title documentation quality**

We have covered the C of O in a separate guide, but it is worth repeating here: the quality of a property's title documentation directly affects its marketability and its value. A property with a clean, registered C of O in the seller's name, with the Governor's Consent up to date, will attract more buyers, attract mortgage-eligible buyers, and close faster than a comparable property with a weaker title position. Sellers who invest in getting their documentation in order before listing typically recover that cost in the sale price.

**4. Security and estate governance**

Gated estates with functioning perimeter walls, managed access, and 24-hour security consistently command a premium over comparable standalone houses on open streets. This is not purely about safety — it is also about the ongoing governance of the shared infrastructure: roads, drains, lighting, and common areas. Estates with an active residents' association and a service charge that is actually collected and spent tend to maintain their fabric and their value better than those without.

If you are buying in a newer estate, ask how long the developer will manage the facilities before handing over to residents, and what the residents' association structure looks like.

**5. Kitchen and bathroom specification**

In Port Harcourt's mid-to-upper market, the kitchen and bathrooms are where buyers make their quickest emotional judgements and where sellers get the most return from targeted renovation. Modern fittings, good tile work, and functional storage in a kitchen or master bathroom will move a property faster and at a higher price than a structurally identical house with original 1990s fittings.

This does not mean full renovation is always worth it before a sale. The right answer depends on the price point, the condition of the rest of the house, and the neighbourhood. If you are thinking about selling and wondering whether to invest in works first, we are happy to give you an honest assessment.

**What this means for buyers**

If you are buying, these five factors are worth checking explicitly for every property you seriously consider — not just the number of bedrooms and the view from the sitting room. Some of them affect value in ways that are difficult to price into an offer; others can be used to negotiate.

Our agents know what to look for and what questions to ask. If you would like guidance on a specific property, we are here.
""".strip(),
    },
    {
        "title": "Renting in Port Harcourt: a practical guide for first-timers",
        "category": "RENTING GUIDE",
        "read_time_minutes": 6,
        "author_name": "Norvel Local Team",
        "excerpt": (
            "From shortlisting to signing: what to expect from the rental process "
            "in Rivers State, and how to protect yourself as a tenant."
        ),
        "featured": False,
        "published": True,
        "content": """
Renting a home in Port Harcourt works differently from renting in the UK, the US, or most of West Africa's other major cities. Understanding the conventions upfront saves a great deal of time, money, and frustration.

**Rents are paid annually, not monthly**

The first thing to know: almost all residential landlords in Port Harcourt require rent to be paid one or two years in advance. Monthly payment is not standard except in serviced apartment buildings with a corporate or expatriate client base. When a listing says ₦7,000,000, that is the annual figure — and you will almost certainly need to pay one or two years upfront at signing.

This means your immediate cash requirement is not ₦7 million. It is ₦7 million plus the second year's rent if the landlord requires two years, plus the agent's fee, plus a caution deposit. Budget accordingly.

**Agent fees**

In Port Harcourt, agency fees for rentals are typically 10 percent of one year's rent, paid by the tenant. For a ₦7 million annual rental, that is ₦700,000 to the agent. Some landlords also charge a legal/agreement fee of ₦50,000 to ₦150,000 to prepare the tenancy agreement. Confirm all costs in writing before you commit to anything.

**What a tenancy agreement should cover**

A properly drafted tenancy agreement will specify: the rental amount and payment schedule; the duration of the tenancy; the caution deposit and the conditions for its return; notice periods for both parties; responsibility for maintenance and repairs; restrictions on alterations, subletting, and use; and the process for renewal. Read it carefully and ask your own solicitor to review it if the value is significant. Do not assume that a standard template protects your interests.

**Caution (security) deposit**

Most landlords require a caution deposit equivalent to one or two months' rent, held as security against damage or unpaid bills. This is separate from the advance rent. Confirm in writing: what deductions can the landlord make, how will the property's condition be assessed at the end of the tenancy, and within what period after departure will the balance be returned?

**Before you sign: what to check**

Walk through the property with the landlord or agent and document the condition of every room with photographs — walls, floors, fittings, appliances — and have this record acknowledged by the landlord. This is your protection when the deposit is returned.

Confirm: Who pays for water, electricity reconnection, and generator maintenance? Is there a borehole or is the building on public mains? What is the current service charge (if applicable) and what does it cover?

**Renewing and ending the tenancy**

Renewal terms should be agreed in writing at least one month before the tenancy expires. Many landlords in Port Harcourt do not give advance notice of a rent increase; they simply name the new figure at renewal. Having the renewal notice period specified in your original agreement gives you time to plan.

If you need to leave before the end of your tenancy, the landlord is not legally obliged to refund the unused portion of the advance rent unless this is stated in the agreement. Try to include a break clause or a subletting provision if there is any chance your circumstances will change during the tenancy period.

**Working with an agent**

A good agent will not only find you a suitable property — they will negotiate the terms, mediate on the agreement, and remain a point of contact if problems arise during the tenancy. We work with both landlords and tenants in Port Harcourt and can help you navigate every stage of the process. If you would like to discuss what you are looking for, get in touch.
""".strip(),
    },
]


class Command(BaseCommand):
    help = "Seed demo properties and blog posts into the database."

    def handle(self, *args, **options):
        self._seed_properties()
        self._seed_blogs()

    def _seed_properties(self):
        created = 0
        for data in PROPERTIES:
            obj, was_created = Property.objects.get_or_create(
                title=data["title"],
                defaults={k: v for k, v in data.items() if k != "title"},
            )
            if was_created:
                created += 1
        self.stdout.write(
            self.style.SUCCESS(f"Properties: {created} created, {len(PROPERTIES) - created} already existed.")
        )

    def _seed_blogs(self):
        created = 0
        for data in BLOG_POSTS:
            obj, was_created = BlogPost.objects.get_or_create(
                title=data["title"],
                defaults={k: v for k, v in data.items() if k != "title"},
            )
            if was_created:
                created += 1
        self.stdout.write(
            self.style.SUCCESS(f"Blog posts: {created} created, {len(BLOG_POSTS) - created} already existed.")
        )
