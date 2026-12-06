*** Settings ***
Documentation     The same acceptance criteria, checked through the web UI's API (app.py).
...               Uses the demo data in data/stock.csv (pasta 500 g).
Library           WebApiLibrary.py
Suite Setup       Start Web App
Suite Teardown    Stop Web App
Test Setup        Reset Demo

*** Test Cases ***
Start page shows the planner
    Start Page Should Show The Planner

AC-01 via UI: two pasta meals with 500 g in stock
    [Tags]    AC-01    R-01    ui
    Plan Meal In UI    pasta_bake
    Plan Meal In UI    pasta_pesto
    Missing Should Be    pasta    300
    UI Reserved Should Be    pasta    500
    UI Shopping List Should Show    pasta    300

AC-02 via UI: cancel releases the reservation and updates the list
    [Tags]    AC-02    ui
    Plan Meal In UI    pasta_bake
    Plan Meal In UI    pasta_pesto
    Cancel Meal In UI    1
    UI Reserved Should Be    pasta    400
    UI Shopping List Should Show    pasta    0

AC-03 via UI: cooking reduces the stock
    [Tags]    AC-03    R-01    ui
    Plan Meal In UI    pasta_bake
    Cook Meal In UI    1
    UI Stock Should Be    pasta    100
    UI Reserved Should Be    pasta    0

Unknown recipe is rejected
    [Tags]    ui
    Plan Meal In UI    pizza
    Last Request Should Be Rejected
