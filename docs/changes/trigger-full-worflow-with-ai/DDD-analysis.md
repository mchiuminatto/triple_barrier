# DDD Analysis

## Scenario Analysis



### Scenario 1: Ideal Path

The trader specify the trading logic in natural language mentioning the instrument or instruments involved, the indicators's and/or oscillators, the entry condition, the exit condition, the risk management and position sizing. 

``` text
On EURUSD, h1, lay two Exponential Moving Averages, one, the fast one of 10 periods and the second, the slow one, of 50 periods.

**Long positions**:

*Entry*: Close above Fast and FAST EMA is above the Slow EMA
Exit: Close below Fast EMA and FAS EMA is below Slow EMA.

***Short positions:***
`
*Entry*: Close below Fast EMA and FAS EMA is below Slow EMA.
*Exit*: Close above Fast and FAST EMA is above the Slow EMA.

**Risk Management**

Stop Loss placed at 2 ATR if 14 periods.

**Position Management**

Keep the position open for at most 10 periods.

```
 
The strategy specification can be sent as plain text or in a file to be uploaded, text or markdown, along with the price data file on which perform the calculations.


Once the logic is sent, the system calculates the features, in the case of the example: EMA10, EMA50 and ATR14. Presents back a plot of a sample of the produced file and request for confirmation of the strategy logic.


```text

**Strategy name**: EMA Cross OVer
***Timeframe***: h1
***Instrument***: EURUSD
***Long Positions***:
***Features***:

- EMA 10 periods
- EMA 50 periods
- ATR 14 periods assumed 14 periods

***Long Positions***
- *Entry*: Open position at $Open_t$ if ($Close_{t-1} > EMA10_{t-1}) \land (EMA10_{t-1} > EMA50_{t-1})$
- *Exit*: Close position at $Open_t$ if $EMA10_{t-1} < EMA50_{t-1}$
- *Take profit placement* at $4 \times ATR14$
- *Time barrier*: 10 periods
- *Stop loss placement*: $2 \times ATR14$

```

Once the trader confirms, the agent pass the parameters to triple barrier and trigger the trades calculation process producing a Jupyter Notebook with the full analysis.



### Scenario 2: Missing information.



The trader specify the trading logic in natural language mentioning the instrument or instruments involved, the indicators's and/or oscillators, the entry condition, the exit condition, the risk management and position sizing, but will omit some elements of the description, like parameters. When that happens the agent will assume values by default and will presented them highlighted in the confirmation message.

``` text
On EURUSD, h1, lay two Exponential Moving Averages, one, the fast one of 10 periods and the second, the slow one, of 50 periods.

**Long positions**:

*Entry*: Close above Fast and FAST EMA is above the Slow EMA
Exit: Close below Fast EMA and FAS EMA is below Slow EMA.

***Short positions:***
`
*Entry*: Close below Fast EMA and FAS EMA is below Slow EMA.
*Exit*: Close above Fast and FAST EMA is above the Slow EMA.

**Risk Management**

Stop Loss placed at 2 ATR

**Position Management**

Keep the position open for at most 10 periods.

```
 
The strategy specification can be sent as plain text or in a file to be uploaded, text or markdown, along with the price data file on which perform the calculations.


Once the logic is sent, the system calculates the features, in the case of the example: EMA10, EMA50. For ATR, assumes the default calculation value, which is 14 periods. Presents back a plot of a sample of the produced file and request for confirmation of the strategy logic.


```text

**Strategy name**: EMA Cross OVer
***Timeframe***: h1
***Instrument***: EURUSD
***Long Positions***:
***Features***:

- EMA 10 periods
- EMA 50 periods
- ATR 14 periods assumed 14 periods

***Long Positions***
- *Entry*: Open position at $Open_t$ if ($Close_{t-1} > EMA10_{t-1}) \land (EMA10_{t-1} > EMA50_{t-1})$
- *Exit*: Close position at $Open_t$ if $EMA10_{t-1} < EMA50_{t-1}$
- *Take profit placement* at $4 \times ATR14$
- *Time barrier*: 10 periods
- *Stop loss placement*: $2 \times ATR14$

```


Once the trader confirms, the agent pass the parameters to triple barrier and trigger the trades calculation process producing a Jupyter Notebook with the full analysis.

