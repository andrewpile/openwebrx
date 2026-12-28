# Copyright (C) 2017 Joseph W. Metcalf
# Modified by James Kitchens 2023
# Additional modifications by Matthew R. McDougal 2024
#
# JK Modifications include, but are not limited to, adding multiple language options,
# adding recording features for alerts, implementation of the Mexico SASMEX alert system,
# adding missing data to the ICAO list, implementing proper country detection, implementation of audio transcription,
# and Python 3.x compatibility.
#
# MRM modifications strip recording and transcription to make a simple no-deps decoder of the message content.
#
# Permission to use, copy, modify, and/or distribute this software for any purpose with or without fee is hereby
# granted, provided that the above copyright notice and this permission notice appear in all copies.
#
# THE SOFTWARE IS PROVIDED "AS IS" AND THE AUTHOR DISCLAIMS ALL WARRANTIES WITH REGARD TO THIS SOFTWARE INCLUDING
# ALL IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS. IN NO EVENT SHALL THE AUTHOR BE LIABLE FOR ANY SPECIAL,
# DIRECT, INDIRECT, OR CONSEQUENTIAL DAMAGES OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
# WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION, ARISING OUT OF OR IN CONNECTION WITH THE
# USE OR PERFORMANCE OF THIS SOFTWARE.
#


import string
from datetime import datetime, timedelta, timezone

from . import defs

def alert_start(JJJHHMM):
    """Convert EAS date string to datetime format, in the closest year as the message does not tell"""
    now = datetime.now(timezone.utc)
    day = timedelta(days=int(JJJHHMM[:3]) - 1, hours=int(JJJHHMM[3:5]), minutes=int(JJJHHMM[5:]))
    years = [datetime(now.year + y, 1, 1, tzinfo=timezone.utc) for y in (-1, 0, 1)]
    return min((year + day for year in years), key=lambda start: abs(start - now))


def fn_dt(dt, format1='%I:%M %p'):
    """Return formated datetime"""
    return dt.strftime(format1)


# ZCZC-ORG-EEE-PSSCCC-PSSCCC+TTTT-JJJHHMM-LLLLLLLL-

def county_decode(input1, COUNTRY, LANG):
    """Convert SAME county/geographic code to text list"""
    P, SS, CCC, SSCCC = input1[:1], input1[1:3], input1[3:], input1[1:]
    if COUNTRY == 'US':
        if SSCCC in defs.SAME_CTYB:
            SAME__LOC = defs.SAME_LOCB
        else:
            SAME__LOC = defs.SAME_LOCA
        if CCC == '000':
            if LANG == 'EN':
                county = 'ALL'
            else:
                county = 'TODOS'
        else:
            county = defs.US_SAME_CODE.get(SSCCC, input1)
        return [' '.join(filter(None, (SAME__LOC.get(P), county))), defs.US_SAME_AREA.get(SS, SS)]
    elif COUNTRY == 'MX':
        if SSCCC in defs.SAME_CTYB:
            # noinspection PyUnusedLocal
            SAME__LOC = defs.SAME_LOCB
        else:
            SAME__LOC = defs.SAME_LOCA
            if CCC == '000':
                if LANG == 'EN':
                    county = 'COUNTRYWIDE'
                else:
                    county = 'EN TODO EL PAIS'
            else:
                county = defs.MX_SAME_CODE[SSCCC]
            return [' '.join(filter(None, (SAME__LOC[P], county))), defs.MX_SAME_AREA[SS]]
    else:
        if CCC == '000':
            if LANG == 'EN':
                county = 'ALL'
            else:
                county = 'TODOS'
        else:
            county = defs.CA_SAME_CODE.get(SSCCC, input1)
        return [county, defs.CA_SAME_AREA.get(SS, SS)]


def get_division(input1, COUNTRY='US', LANG='EN'):
    if COUNTRY == 'US':
        # noinspection PyBroadException
        try:
            DIVISION = defs.FIPS_DIVN[input1]
            if not DIVISION:
                DIVISION = 'areas'
        except:
            DIVISION = 'counties'
    elif COUNTRY == 'MX':
        if LANG == 'EN':
            # noinspection PyBroadException
            try:
                DIVISION = defs.FIPS_DIVN[input1]
                if not DIVISION:
                    DIVISION = 'areas'
            except:
                DIVISION = 'municipalities'
        else:
            # noinspection PyBroadException
            try:
                DIVISION = defs.FIPS_DIVN[input1]
                if not DIVISION:
                    DIVISION = 'áreas'
            except:
                DIVISION = 'municipios'
    else:
        DIVISION = 'areas'
    return DIVISION


def get_event(input1, LANG):
    events = defs.SAME__EEE__SP if LANG == 'SP' else defs.SAME__EEE
    return events.get(input1) or ' '.join(['Unknown', defs.SAME_UEEE.get(input1[2:], input1)])


def alert_length(TTTT):
    return timedelta(hours=int(TTTT[:2]), minutes=int(TTTT[2:]))


def get_location(STATION=None, TYPE=None):
    location = ''
    if TYPE == 'NWS':
        # noinspection PyBroadException
        try:
            # CHANGED WITHOUT TESTING
            location = defs.ICAO_LIST[STATION]
        except:
            pass
    return location


def readable_message(ORG, EEE, PSSCCC, end, STATION, TYPE, LLLLLLLL, COUNTRY, LANG='EN'):
    text = defs.MSG__TEXT[LANG]
    location = get_location(STATION, TYPE)
    organization = defs.SAME__ORG[LANG].get(ORG) or {
        'NAME': {COUNTRY: ' '.join(['Unknown originator', ORG])}, 'PLURAL': False, 'ARTICLE': {COUNTRY: ''}
    }
    MSG = [text['MSG1'].format(
        article=text.get(organization['ARTICLE'][COUNTRY], '').title(),
        organization=organization['NAME'][COUNTRY],
        preposition=text['IN'] if location != '' else '',
        location=location,
        has=text['HAVE'] if organization['PLURAL'] else text['HAS'],
        event=get_event(EEE, LANG),
        end=fn_dt(end.astimezone()))]
    current_state = None
    for idx, item in enumerate(PSSCCC):
        county, state = county_decode(item, COUNTRY, LANG)
        if current_state != state:
            DIVISION = get_division(PSSCCC[idx][1:3], COUNTRY, LANG)
            MSG += [text['MSG2'].format(conjunction='' if idx == 0 else text['AND'], state=state, division=DIVISION)]
            current_state = state
        MSG += [text['MSG3'].format(
            county=county if county != state else text['ALL'].upper(),
            punc=',' if idx != len(PSSCCC) - 1 else '.')]
    MSG += [text['MSG4']]
    MSG += [''.join(['(', LLLLLLLL, ')'])]
    return ''.join(MSG)


def clean_msg(same):
    valid_chars = ''.join([string.ascii_uppercase, string.digits, '+-/*'])
    same = same.upper()  # Uppercase
    msgidx = same.find('ZCZC')
    if msgidx != -1:
        same = same[msgidx:]  # Left Offset
    same = ''.join(same.split())  # Remove whitespace
    same = ''.join(filter(lambda x: x in valid_chars, same))  # Valid ASCII codes only
    slen = len(same) - 1
    if same[slen] != '-':
        ridx = same.rfind('-')
        offset = slen - ridx
        if offset <= 8:
            same = ''.join([same.ljust(slen + (8 - offset) + 1, '?'), '-'])  # Add final dash and/or pad location field

    return same


def get_country(PSSCCC_list, LLLLLLLL):
    """Tell the country by the location codes, and return the codes known there"""
    tables = {'US': defs.US_SAME_CODE, 'CA': defs.CA_SAME_CODE, 'MX': defs.MX_SAME_CODE}
    known = {
        country: [code for code in PSSCCC_list if code[1:] in table] for country, table in tables.items()
    }
    # The US and Canada share some codes. Canadian stations call themselves "EC/GC/CA".
    if LLLLLLLL.endswith('/CA'):
        order = ['CA', 'US', 'MX']
    else:
        order = ['US', 'CA', 'MX']
    # First one wins if equal
    country = max(order, key=lambda c: len(known[c]))
    return country, known[country]


def same_decode_string(same, lang='EN'):
    msgs = []
    while len(same):
        # noinspection PyBroadException
        try:
            same = clean_msg(same)
        except:
            return msgs
        msgidx = same.find('ZCZC')
        if msgidx == -1:
            return msgs
        # New message
        try:
            S1, S2 = same[msgidx:].split('+', 1)
            ZCZC, ORG, EEE, PSSCCC = S1.split('-', 3)
            TTTT, JJJHHMM, LLLLLLLL, tail = S2.split('-', 3)
            start, length = alert_start(JJJHHMM), alert_length(TTTT)
        except ValueError:
            return msgs
        # Station doesn't have to have a /
        STATION, _, TYPE = LLLLLLLL.partition('/')
        PSSCCC_list = PSSCCC.split('-')
        COUNTRY, known = get_country(PSSCCC_list, LLLLLLLL)
        # An alert for unknown places is still an alert
        PSSCCC_list = sorted(known or PSSCCC_list)
        end = start + length
        msgs += [{
            'originator': ORG,
            'event': EEE,
            'country': COUNTRY,
            'areas': PSSCCC_list,
            'start_time': start,
            'duration': int(length.total_seconds()),
            'end_time': end,
            'station': LLLLLLLL,
            'msg': readable_message(ORG, EEE, PSSCCC_list, end, STATION, TYPE, LLLLLLLL, COUNTRY, lang)
        }]
        # Move ahead and look for more
        same = tail
    return msgs
