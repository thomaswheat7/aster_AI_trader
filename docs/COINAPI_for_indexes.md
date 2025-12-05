Principal Market Price Index (PRIMKT)
The PRIMKT Index identifies and utilizes data from the most significant trading venue for each asset pair, providing a focused view of price discovery in the most liquid markets.
Key Features:
Designed to follow the guidelines regarding fair value measurement issued by the International Financial Reporting Standards and the Association of International Certified Professional Accountants, specifically standards IFRS 13 and FASB ASC 820
Utilizes assets price from singular point of time
Uses a clear, easy-to check methodology
Methodology Overview:
PRIMKT determines the exchange with the highest trading volume for each asset pair over a specified period. It then uses the most recent price from this "principal market" as the definitive index value.
Use Cases:
Fair value measurement
Preparing financial statements

Volume-Weighted Average Price Index (VWAP)
The VWAP Index is our flagship offering, providing a robust measure of average asset prices weighted by trading volume over a 24-hour period.
Key Features:
Provides a comprehensive view of the cryptocurrency market by incorporating data from multiple exchanges
Represents market activity over a 24-hour period
Reflects both price movements and trading liquidity
Methodology Overview:
The VWAP Index aggregates trade data from selected exchanges, calculating a weighted average price based on trading volumes.
Use Cases:
Indicator of market trends and liquidity
Benchmark for portfolio valuation



CoinAPI Volatility Index (CAPIVIX)
The CAPIVIX Index measures market expectations of future volatility for major cryptocurrencies, providing a standardized gauge of market sentiment and risk perception similar to the VIX index in traditional markets.
Key Features:
Calculates expected 30-day volatility for BTC/USD and ETH/USD
Incorporates options data from multiple major derivatives exchanges
Uses a methodology similar to the widely-accepted VIX calculation
Updates in near real-time to reflect changing market conditions
Methodology Overview:
CAPIVIX utilizes near-term and next-term options prices to derive expected volatility, incorporating put-call parity and variance calculations to produce a forward-looking volatility measure.
Use Cases:
Risk management and hedging strategies
Market sentiment analysis
Portfolio volatility forecasting
Options trading strategy development
Cryptocurrency market research







WebSocket Index API
Market Data - WebSocket API
WebSocket endpoint provides real-time index value streaming which works in Subscribe-Publish communication model. After establishing a WebSocket connection with us, you will need to send a Hello message documented below.

If everything is correct, we will provide you with a continuous stream of real-time market data updates.
Implemented Standards:
HTTP/1.0
HTTP/1.1
HTTP/2
HTTP/3 + QUIC
WebSocket
caution
Your WebSocket client implementation must comply with the "v13" version of the protocol documented in the RFC6455, including responding with the "Pong" message each time we will send "Ping" (every minute), failure to respond with the "Pong" from your WebSocket client will cause a connection to be closed.





Endpoints
Enviroment
Encryption
Value
Region
Production
Yes
wss://ws-api.indexes.coinapi.io
GeoDNS (auto-routing)
For testing, debugging and development purposes we are recommending:
wscat client from the npm package repository: https://github.com/websockets/wscat
sandy standalone WebSocket client with our message templates available at: https://app.gosandy.io/?url=https://raw.githubusercontent.com/coinapi/coinapi-sdk/master/data-api/sandy-ws-v1.json&u=Ar



General
Hello OUT
Example hello message for subscription to indexes IDX_REFRATE_PRIMKT_BTC_USD and IDX_REFRATE_PRIMKT_ETH_USD :
{
  "type": "hello",
  "heartbeat": false,
  "subscribe_filter_index_id": ["IDX_REFRATE_PRIMKT_BTC_USD", "IDX_REFRATE_PRIMKT_ETH_USD"]
}
Subscribe OUT
The WebSocket API has been enhanced to support dynamic subscription management through subscribe and unsubscribe messages. These allow for more granular control over the data streams without the need to resend the entire subscription scope as previously required with the hello message.
To subscribe to additional data types or filters without overriding existing subscriptions, send a subscribe message:
Example subscribe message for index values related to "IDX_REFRATE_PRIMKT_BTC_USDT" index:
{
  "type": "subscribe",
  "heartbeat": true,
  "subscribe_filter_index_id": ["IDX_REFRATE_PRIMKT_BTC_USDT"]
}
This message adds subscriptions to the specified data types and filters, augmenting any existing subscriptions maintained in the session.
Unsubscribe OUT
Similarly, to remove specific data types or filters from your current subscription, send an unsubscribe message:
Example unsubscribe message to remove index values subscription for "IDX_REFRATE_PRIMKT_ETH_USD":
{
  "type": "unsubscribe",
  "heartbeat": true,
  "subscribe_filter_index_id": ["IDX_REFRATE_PRIMKT_ETH_USD"]
}
The unsubscribe message removes the specified subscriptions without affecting other existing subscriptions.
Subscribe vs Hello
In the realm of subscription management, three key actions allow you to fine-tune your information feed according to evolving requirements:
Subscribe: This action expands your current subscription scope by adding new elements without discarding any existing ones. It's particularly useful for tailoring your feed as your interests or information needs grow.
Unsubscribe: Through this option, you can selectively remove specific elements from your current subscription. It's an efficient way to declutter your feed by eliminating content that no longer serves your needs, without affecting the rest of your subscriptions.
Hello: Use this command to initiate a fresh start. It clears your existing subscription slate and sets up a new scope from scratch. Opt for this when a complete overhaul of your subscriptions is needed, rather than just an adjustment.

After your WebSocket connection is established, you must send us a hello or subscribe message which contains:
Stream preferences (Heartbeat and subscription details)
API key for authorization
If your message will be incorrect, we will send you error message and disconnect connection afterwards.
Hello message can be repeated, each one will cause subscription scope override without interruption of your WebSocket connection.
Message parameters
Parameter
Type
Description
type
string
Message type, must be equal to one of the values: hello, subscribe or unsubscribe
heartbeat
bool
true to receive Heartbeat message every second, otherwise false
subscribe_filter_index_id
string[]
Filter data to messages which are related to at least one of the listed indexes (optional, if not provided then stream will not be filtered by index)
subscribe_update_limit_ms_index
int
Minumum delay in milliseconds between updates for the same index (optional)
Error handling
Example JSON error message is structured like this:
{
  "type": "error",
  "message": "Invalid API key"
}
You need to be prepared to receive an error message from us when you send something wrong; all errors are permanent and you should expect that the underlying WebSocket connection will be closed by us after sending an error message.
info
Good practice is to store all error messages somewhere for further manual review.
Data buffering
Data buffering JSON error message is structured like this:
{
  "type": "error",
  "message": "Reached maximum allowed buffered messages for this connection."
}
The stream will send the data to the client as fast as possible; this can result in a high volume of data in cases where the subscription scope is broad. If our server cannot write data to the stream because of the TCP backpressure most likely caused by your client is not reading the data fast enough, or there is not enough network bandwidth available, we will buffer the messages to allow your client to catch up. However, when the buffer is full, a disconnect will be initiated from the server-side, and the buffered messages are dropped, and they will not be resent to the client.
One way to identify when your client is falling behind is to compare the CoinAPI time of the messages being received with your current time on the client and track this metric over time. Make sure your clock is synchronized correctly and do not have a drift.
The possible causes of the buffering are limited and are related to:
Bandwidth bottleneck, eg.
Internet connection instability
Not enough bandwidth to receive a full stream.
Network card or link saturation.
I am not receiving messages fast enough, eg.
Lack of the thread separation between the (a) receiving thread or (b) parsing or (c) processing operations.
No CPU affinity on the receiving thread.
CPU bottleneck on the receiving thread.
Infrequent collection of the data from the TCP stack.
Heap allocation per message and Garbage Collector pressure.
If your client is unable to receive messages fast enough because of the issues listed above, then these things will happen:
1. Your client TCP stack will be full, and TCP window will be closed to inform us that you can't receive more data and we should not send to you
2. Our TCP stack queue will be full because we couldn't send you more data
3. We will internally create a limited queue of the messages to deliver when the channel is available again (this could cause the delay on the real-time data before the gaps will appear)
4. If the queue is full, then we will disconnect you.
To minimize the occurrence of disconnects:
Make sure that your client is reading the stream fast enough. Typically you should not do any real processing work as you read the stream. Read the stream and hand the activity to another thread/process/data store to do your processing asynchronously.
Make sure that your data center has inbound bandwidth sufficient to accomodate large sustained data volumes as well as significantly larger spikes (e.g. 10x normal volume).
The current default queue size per connection is 131 072 messages.


Messages
Index IN
Index value message JSON is structured like this:
{
  "type": "index",
  "index_id": "IDX_REFRATE_PRIMKT_BTC_USD",
  "time_coinapi": "2017-03-18T22:42:21.0000000Z",
  "value": 1085.72276,
}
Index value message is sent for each update of certain .
Message variables
Variable
Description
type
Message type, always index
index_id
Index identifier
time_coinapi
CoinAPI time for which value of index was calulated
value
Value of index
Reconnect IN
Reconnect message is sent by the server to all connected clients when the server will be restarted or shut down at the defined exact time included in the message content. After the period specified in message passes, the client must expect that the underlying WebSocket connection will be closed from the server-side. A new connection will automatically be established to a different server.
The correct way of handling this event depends on the specific requirements of the integration, but we can define standard ways how to handle it:
Wait for the connection to be closed and reconnect
Reconnect immediately after receiving the message
Upon receiving the message, establish a second connection, and subscribe to the same scope of data. When the first connection is disconnected, do not reconnect it and instead transparently switch the data streams between connections. This method requires more implementation as a transparent switch of the data stream must not break the sequence for streams published using the initial snapshot and update messages.
Example JSON reconnect message is structured like this:
{
  "type": "reconnect",
  "within_seconds": 10,
  "before_time": "2020-08-06T19:19:09.7035429Z",
}
Message variables
Variable
Description
type
Message type, always reconnect
within_seconds
Seconds within which reconnection should be performed.
before_time
Time before which reconnection should be performed.
Heartbeat IN
Heartbeat message JSON is structured like this:
{
  "type": "heartbeat"
}
Heartbeat message is sent to you every time there is one second of silence in communication between us, if you agreed on this feature in Hello message.
tip
WebSocket working on TCP protocol which doesn’t have the feature indicating that the connection is broken without trying exchange data over it. As you will not be actively sending messages to us, with Heartbeat you can distinguish a situation where there are no market data updates for you (Heartbeat is delivered but no market data updates) or connection between us is broken (Heartbeat and market data updates are not delivered).



