*** Settings ***
Documentation     Open items from Lecture 4/5: TC-13 (several flatmates at the same time)
...               and TC-14 (UI response time below 2 s). Both run against the real web
...               server (app.py, ThreadingHTTPServer) through its JSON API.
...               Every test starts with a fresh demo state (pasta 500 g).
Library           WebApiLibrary.py
Suite Setup       Start Web App
Suite Teardown    Stop Web App
Test Setup        Reset Demo

*** Test Cases ***
TC-13 Three flatmates plan meals at the same time
    [Documentation]    15 overlapping plan requests (3 people x 5 x pasta_pesto, 400 g each).
    ...                Expected: no request lost, no duplicate meal id, only the 500 g in stock
    ...                is reserved and the rest (15 x 400 - 500 = 5500 g) goes on the shopping list.
    [Tags]    TC-13    R-01    AC-01    ui    concurrency
    Flatmates Plan Meals At The Same Time    pasta_pesto    5
    Number Of Planned Meals Should Be    15
    UI Reserved Should Be    pasta    500
    UI Shopping List Should Show    pasta    5500
    Rule R01 Should Hold For Every Item

TC-13 Parallel planning repeated ten times stays consistent
    [Documentation]    Repeats the race ten times, because a race condition does not show on every run.
    [Tags]    TC-13    R-01    ui    concurrency
    FOR    ${round}    IN RANGE    10
        Reset Demo
        Flatmates Plan Meals At The Same Time    pasta_bake    3
        Number Of Planned Meals Should Be    9
        UI Reserved Should Be    pasta    500
        Rule R01 Should Hold For Every Item
    END

TC-14 Every API call answers within 2 seconds
    [Documentation]    120 timed calls (state, plan, cancel, cook, purchase). The slowest is written to the log.
    [Tags]    TC-14    ui    performance
    Every API Call Should Answer Within    2.0    20
