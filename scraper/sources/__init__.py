"""
Job portal and ATS sources package for Java Fresher Job Tracker.
Provides unified connectors for:
- LinkedIn (Targeted searches across Hyderabad, Bengaluru, Pune, Delhi NCR, Chennai, Mumbai)
- Shine (Indian consultancies, startups, mid-sized and large IT services)
- Greenhouse (Active India boards: Okta, Stripe, GitLab, Rubrik, Twilio, Datadog, MongoDB, etc.)
- Lever (Active India boards: CRED, Veeva, Postman, etc.)
- Jobicy (Official Developer API)
- Remotive (Official Developer API)
- Ashby (Global boards with India presence)
- Company Career Pages & ATS
- Indeed
- Naukri
- Wellfound
- Hiring Cafe
"""

from .linkedin import LinkedInSource
from .shine import ShineSource
from .greenhouse import GreenhouseSource
from .lever import LeverSource
from .jobicy import JobicySource
from .remotive import RemotiveSource
from .ashby import AshbySource
from .company_careers import CompanyCareersSource
from .indeed import IndeedSource
from .naukri import NaukriSource
from .wellfound import WellfoundSource
from .hiringcafe import HiringCafeSource

__all__ = [
    "LinkedInSource",
    "ShineSource",
    "GreenhouseSource",
    "LeverSource",
    "JobicySource",
    "RemotiveSource",
    "AshbySource",
    "CompanyCareersSource",
    "IndeedSource",
    "NaukriSource",
    "WellfoundSource",
    "HiringCafeSource",
]
