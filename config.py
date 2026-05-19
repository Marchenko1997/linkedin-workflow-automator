from pathlib import Path

LIKES_QUERIES = [
    "scraping hiring",
    "scraper hiring",
    "data extraction hiring",
    "automation developer hiring",
    "Python developer hiring",
    "data engineer hiring",
    "data analyst hiring",
    "API developer hiring",
    "backend developer hiring",
    "software engineer hiring",
    "workflow automation hiring",
    "AI automation hiring",
    "lead generation hiring",
    "data enrichment hiring",
    "CRM enrichment hiring",
    "B2B data hiring",
    "price monitoring hiring",
    "real estate data hiring",
    "ecommerce data hiring",
    "Playwright developer hiring",
    "reverse engineering hiring",

    "digital agency",
    "marketing agency",
    "SEO agency",
    "lead generation agency",
    "web design agency",
    "development agency",
    "software agency",
    "automation agency",
    "AI agency",
    "data agency",
    "growth agency",
    "performance marketing agency",
    "real estate marketing agency",
    "ecommerce agency",
    "B2B lead generation agency",


    # "Web scraping",
    # 'web development',

    # "AI Automation",

    # "agency founder",
    # "agency co-founder",
    # "agency owner",
    # "agency CEO",
    # "agency managing director",
    # "agency partner",
    # "agency principal",
    # "agency head of growth",
    # "agency head of operations",
    # "agency director",
    # "agency CTO",
]

FOLLOWS_QUERIES = [
    "Web Design",
    "Marketing Agency",
    "AI Automation",
]

CONNECT_QUERIES = [
    "Web Design",
    "Marketing Agency",
    "AI Automation",
]

LIKES_PER_QUERY = 10
FOLLOWS_PER_QUERY = 30
CONNECTS_PER_QUERY = 30

PAUSE_BETWEEN_ACTIONS = (2, 4)
PAUSE_BETWEEN_QUERIES = (10, 20)
SCROLL_DISTANCE = (400, 1200)
SCROLL_PAUSE = (1.5, 4.5)
RECYCLE_EVERY_N_ACTIONS = 500
PAUSE_BETWEEN_VARIANTS = (3, 6)
LIKES_MAX_EMPTY_SCROLLS = 15

PEOPLE_SEARCH_MAX_PAGES = 10
ENABLE_PEOPLE_SEARCH_FOLLOW_FALLBACK = False

ALREADY_FOLLOWING_MARKERS = (
    "отслеживаете",
    "following",
)

PROFILE_DIR = Path("./profiles/linkedin")
LIKED_FILE = Path("./data/liked_posts.json")
FOLLOWED_FILE = Path("./data/followed_users.json")
CONNECTED_FILE = Path("./data/connected_users.json")
FIRST_RUN_WAIT = 1000
