*** Settings ***
Documentation     The same acceptance criteria, checked through the web UI's API (app.py).
...               Uses the demo data in data/stock.csv (pasta 500 g) and the synthetic
...               test users in data/users.json (max 1111, joao 2222, sohrab 3333).
...               Every test starts logged in as Max with a fresh demo state.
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

AC-04 A planned meal belongs to the person who planned it
    [Tags]    AC-04    ui
    Plan Meal In UI    pasta_bake
    Meal Should Belong To    1    max

AC-04 The owner can cancel their own meal
    [Tags]    AC-04    ui
    Plan Meal In UI    pasta_bake
    Cancel Meal In UI    1
    Last Request Should Succeed
    Meal Should Not Exist    1

AC-04 Another flatmate cannot cancel or cook someone else's meal
    [Tags]    AC-04    ui
    Plan Meal In UI    pasta_bake
    Log In As    joao    2222
    Cancel Meal In UI    1
    Last Request Should Be Rejected    403
    Cook Meal In UI    1
    Last Request Should Be Rejected    403
    Meal Should Exist    1
    UI Reserved Should Be    pasta    400

AC-04 Reset demo cannot delete someone else's meals
    [Documentation]    Lecture 5 finding F-5: "Reset demo" deleted all meals for anyone logged in.
    [Tags]    AC-04    ui    finding-5
    Plan Meal In UI    pasta_bake
    Log In As    joao    2222
    Reset Demo In UI
    Last Request Should Be Rejected    403
    Meal Should Exist    1
    UI Reserved Should Be    pasta    400

AC-04 Regression: reset still works when all meals are your own
    [Tags]    AC-04    ui    finding-5    regression
    Plan Meal In UI    pasta_bake
    Reset Demo In UI
    Last Request Should Succeed
    Meal Should Not Exist    1
    UI Reserved Should Be    pasta    0

AC-04 Without login nothing can be changed
    [Tags]    AC-04    ui
    Log Out
    Plan Meal In UI    pasta_bake
    Last Request Should Be Rejected    401

AC-04 Wrong PIN is rejected
    [Tags]    AC-04    ui
    Log Out
    Log In As    sohrab    0000
    Last Request Should Be Rejected    401
    Plan Meal In UI    pasta_bake
    Last Request Should Be Rejected    401

The inventory shows who reserved what
    [Tags]    ui
    Plan Meal In UI    pasta_bake
    Log In As    sohrab    3333
    Plan Meal In UI    pasta_pesto
    UI Reserved By Should Be    pasta    Max    400
    UI Reserved By Should Be    pasta    Sohrab    100

A new recipe can be added and planned
    [Tags]    ui
    Add Recipe In UI    Omelette    egg=3    cheese=50
    Last Request Should Succeed
    ${result}=    Plan Meal In UI    omelette
    Missing Should Be    egg    3
    Add Purchase In UI    egg    6
    UI Reserved Should Be    egg    3
    UI Shopping List Should Show    egg    0
