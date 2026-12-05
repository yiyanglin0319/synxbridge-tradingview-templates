//+------------------------------------------------------------------+
//| LocalWebhookReceiverEA.mq5                                       |
//| Educational demo: parse a local alert JSON file and show the     |
//| order flow on THIS terminal only.                                |
//|                                                                  |
//| This expert does not connect to SynxBridge (or any other)        |
//| production server. Do not enter production webhook URLs here.    |
//| MIT License. Source-only in this repository; not compiled here.  |
//+------------------------------------------------------------------+
#property copyright "SynxBridge"
#property link      "https://github.com/yiyanglin0319/synxbridge-tradingview-templates"
#property version   "0.20"
#property description "Local teaching demo: read alert JSON and place or close orders on this terminal. Does not connect to SynxBridge servers."
#property strict

#include <Trade/Trade.mqh>

input string InpSecret           = "YOUR_LOCAL_SECRET"; // Must match the JSON "secret"
input string InpFileName         = "LocalWebhookSignal.json"; // File in MQL5/Files or Common\\Files
input bool   InpUseCommonFolder  = false;               // true = Common files folder
input int    InpTimerSeconds     = 2;                   // How often to look for a new file
input ulong  InpMagic            = 2601206;             // Magic number; only these positions are closed
input bool   InpDryRun           = true;                // true = log only, do not send orders
input double InpMaxLots          = 1.0;                 // Hard cap on entry volume
input uint   InpDeviationPoints  = 30;                  // Market order slippage in points
input int    InpMaxSpreadPoints  = 0;                   // 0 = do not check spread
input bool   InpEnableLocalHttp  = false;               // Optional poll of 127.0.0.1 only
input string InpLocalHttpUrl     = "http://127.0.0.1:8765/latest"; // Ignored unless host is 127.0.0.1

CTrade Trade;

//+------------------------------------------------------------------+
int OnInit()
  {
   if(StringLen(InpSecret) < 8)
     {
      Print("Init failed: InpSecret is too short. Choose your own local secret (8+ characters) and put the same value in the JSON.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(StringFind(InpSecret, "YOUR_LOCAL_SECRET") >= 0)
     {
      Print("Init failed: replace YOUR_LOCAL_SECRET with a password you choose. Do not use a production webhook secret.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpTimerSeconds < 1)
     {
      Print("Init failed: InpTimerSeconds must be at least 1.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpFileName == "")
     {
      Print("Init failed: InpFileName must not be empty.");
      return(INIT_PARAMETERS_INCORRECT);
     }
   if(InpEnableLocalHttp && !IsLocalhostUrl(InpLocalHttpUrl))
     {
      Print("Init failed: localhost poll is only allowed for http://127.0.0.1/... Refusing any other host.");
      return(INIT_PARAMETERS_INCORRECT);
     }

   Trade.SetExpertMagicNumber((long)InpMagic);
   Trade.SetDeviationInPoints(InpDeviationPoints);
   Trade.SetAsyncMode(false);
   EventSetTimer(InpTimerSeconds);
   Print("LocalWebhookReceiverEA v0.20 started. DryRun=", InpDryRun,
         " file=", InpFileName,
         " common=", InpUseCommonFolder,
         ". This EA does not connect to SynxBridge production servers.");
   return(INIT_SUCCEEDED);
  }

//+------------------------------------------------------------------+
void OnDeinit(const int reason)
  {
   EventKillTimer();
  }

//+------------------------------------------------------------------+
void OnTick()
  {
  }

//+------------------------------------------------------------------+
void OnTimer()
  {
   if(InpEnableLocalHttp)
      PollLocalhost();

   string raw;
   if(!ReadSignalFile(raw))
      return;

   // Remove the file first so a bad payload is not retried forever.
   DeleteSignalFile();

   string err;
   if(!ProcessSignalJson(raw, err))
      Print("Signal rejected: ", err);
  }

//+------------------------------------------------------------------+
bool IsLocalhostUrl(const string url)
  {
   string u = url;
   StringTrimLeft(u);
   StringTrimRight(u);
   StringToLower(u);
   return(StringFind(u, "http://127.0.0.1") == 0);
  }

//+------------------------------------------------------------------+
int FileFlags()
  {
   int flags = FILE_TXT | FILE_ANSI | FILE_SHARE_READ;
   if(InpUseCommonFolder)
      flags |= FILE_COMMON;
   return(flags);
  }

//+------------------------------------------------------------------+
bool ReadSignalFile(string &out)
  {
   if(!FileIsExist(InpFileName, InpUseCommonFolder ? FILE_COMMON : 0))
      return(false);
   int h = FileOpen(InpFileName, FileFlags() | FILE_READ);
   if(h == INVALID_HANDLE)
     {
      Print("Cannot open signal file, error ", GetLastError());
      return(false);
     }
   out = "";
   while(!FileIsEnding(h))
      out += FileReadString(h);
   FileClose(h);
   StringTrimLeft(out);
   StringTrimRight(out);
   return(StringLen(out) > 0);
  }

//+------------------------------------------------------------------+
void DeleteSignalFile()
  {
   if(!FileDelete(InpFileName, InpUseCommonFolder ? FILE_COMMON : 0))
      Print("Warning: could not delete signal file, error ", GetLastError());
  }

//+------------------------------------------------------------------+
void PollLocalhost()
  {
   if(!IsLocalhostUrl(InpLocalHttpUrl))
      return;
   char result[];
   char post[];
   string headers;
   ResetLastError();
   int code = WebRequest("GET", InpLocalHttpUrl, "", 3000, post, result, headers);
   if(code != 200)
      return;
   string body = CharArrayToString(result, 0, WHOLE_ARRAY, CP_UTF8);
   StringTrimLeft(body);
   StringTrimRight(body);
   if(StringLen(body) == 0 || StringFind(body, "{") < 0)
      return;
   int flags = FILE_TXT | FILE_ANSI | FILE_WRITE | FILE_REWRITE;
   if(InpUseCommonFolder)
      flags |= FILE_COMMON;
   int h = FileOpen(InpFileName, flags);
   if(h == INVALID_HANDLE)
      return;
   FileWriteString(h, body);
   FileClose(h);
  }

//+------------------------------------------------------------------+
string JsonGetString(const string json, const string key, const string fallback)
  {
   string pattern = "\"" + key + "\"";
   int k = StringFind(json, pattern);
   if(k < 0)
      return(fallback);
   int colon = StringFind(json, ":", k + StringLen(pattern));
   if(colon < 0)
      return(fallback);
   int i = colon + 1;
   int n = StringLen(json);
   while(i < n)
     {
      ushort ch = StringGetCharacter(json, i);
      if(ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n')
        {
         i++;
         continue;
        }
      break;
     }
   if(i >= n)
      return(fallback);
   if(StringGetCharacter(json, i) == '"')
     {
      i++;
      string acc = "";
      while(i < n)
        {
         ushort ch = StringGetCharacter(json, i);
         if(ch == '\\' && i + 1 < n)
           {
            acc += ShortToString(StringGetCharacter(json, i + 1));
            i += 2;
            continue;
           }
         if(ch == '"')
            break;
         acc += ShortToString(ch);
         i++;
        }
      return(acc);
     }
   string acc = "";
   while(i < n)
     {
      ushort ch = StringGetCharacter(json, i);
      if(ch == ',' || ch == '}' || ch == ' ' || ch == '\t' || ch == '\r' || ch == '\n')
         break;
      acc += ShortToString(ch);
      i++;
     }
   return(acc);
  }

//+------------------------------------------------------------------+
double JsonGetNumber(const string json, const string key, const double fallback)
  {
   string raw = JsonGetString(json, key, "");
   if(StringLen(raw) == 0)
      return(fallback);
   return(StringToDouble(raw));
  }

//+------------------------------------------------------------------+
bool TradingIsAllowed(const string symbol, string &err)
  {
   if(!TerminalInfoInteger(TERMINAL_TRADE_ALLOWED))
     {
      err = "terminal trading is not allowed";
      return(false);
     }
   if(!MQLInfoInteger(MQL_TRADE_ALLOWED))
     {
      err = "expert trading is not allowed";
      return(false);
     }
   if(StringLen(symbol) == 0)
      return(true);
   long mode = SymbolInfoInteger(symbol, SYMBOL_TRADE_MODE);
   if(mode == SYMBOL_TRADE_MODE_DISABLED)
     {
      err = "trading is disabled for " + symbol;
      return(false);
     }
   return(true);
  }

//+------------------------------------------------------------------+
void ApplyFillingMode(const string symbol)
  {
   const long modes = SymbolInfoInteger(symbol, SYMBOL_FILLING_MODE);
   if((modes & SYMBOL_FILLING_IOC) == SYMBOL_FILLING_IOC)
      Trade.SetTypeFilling(ORDER_FILLING_IOC);
   else if((modes & SYMBOL_FILLING_FOK) == SYMBOL_FILLING_FOK)
      Trade.SetTypeFilling(ORDER_FILLING_FOK);
   else
      Trade.SetTypeFilling(ORDER_FILLING_RETURN);
  }

//+------------------------------------------------------------------+
bool StopsAreValid(const string symbol, const double price, const double sl, const double tp, string &err)
  {
   if(sl <= 0.0 && tp <= 0.0)
      return(true);
   double point = SymbolInfoDouble(symbol, SYMBOL_POINT);
   if(point <= 0)
     {
      err = "invalid point size";
      return(false);
     }
   int stops  = (int)SymbolInfoInteger(symbol, SYMBOL_TRADE_STOPS_LEVEL);
   int freeze = (int)SymbolInfoInteger(symbol, SYMBOL_TRADE_FREEZE_LEVEL);
   int min_pts = MathMax(stops, freeze);
   if(sl > 0.0)
     {
      int dist = (int)MathRound(MathAbs(price - sl) / point);
      if(dist < min_pts)
        {
         err = "stop loss is closer than the broker stop or freeze level";
         return(false);
        }
     }
   if(tp > 0.0)
     {
      int dist = (int)MathRound(MathAbs(price - tp) / point);
      if(dist < min_pts)
        {
         err = "take profit is closer than the broker stop or freeze level";
         return(false);
        }
     }
   return(true);
  }

//+------------------------------------------------------------------+
bool ProcessSignalJson(const string json, string &err)
  {
   string secret = JsonGetString(json, "secret", "");
   if(secret != InpSecret)
     {
      err = "secret does not match InpSecret";
      return(false);
     }

   string account = JsonGetString(json, "account", "");
   if(StringLen(account) > 0)
     {
      string cur = IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN));
      if(account != cur)
        {
         err = "account field does not match the terminal login; signal ignored";
         return(false);
        }
     }

   string action = JsonGetString(json, "action", "");
   StringToLower(action);
   string symbol = JsonGetString(json, "symbol", "");
   StringTrimLeft(symbol);
   StringTrimRight(symbol);
   int colon = StringFind(symbol, ":");
   if(colon >= 0)
      symbol = StringSubstr(symbol, colon + 1);

   if(action != "close_all" && StringLen(symbol) == 0)
     {
      err = "symbol is required for this action";
      return(false);
     }
   if(StringLen(symbol) > 0 && !SymbolSelect(symbol, true))
     {
      err = "symbol not found on this broker: " + symbol;
      return(false);
     }
   if(!TradingIsAllowed(symbol, err))
      return(false);

   double lots = JsonGetNumber(json, "lots", 0);
   double sl_pts = JsonGetNumber(json, "sl", 0);
   double tp_pts = JsonGetNumber(json, "tp", 0);

   Print("Parsed action=", action, " symbol=", symbol, " lots=", lots,
         " sl=", sl_pts, " tp=", tp_pts, " dryRun=", InpDryRun);

   if(action == "buy")
      return(OpenMarket(symbol, ORDER_TYPE_BUY, lots, sl_pts, tp_pts, err));
   if(action == "sell")
      return(OpenMarket(symbol, ORDER_TYPE_SELL, lots, sl_pts, tp_pts, err));
   if(action == "close_buy")
      return(CloseByType(symbol, POSITION_TYPE_BUY, err));
   if(action == "close_sell")
      return(CloseByType(symbol, POSITION_TYPE_SELL, err));
   if(action == "close_all")
      return(CloseAllOnSymbol(symbol, err));
   if(action == "reverse_buy")
     {
      if(!CloseByType(symbol, POSITION_TYPE_SELL, err))
         return(false);
      return(OpenMarket(symbol, ORDER_TYPE_BUY, lots, sl_pts, tp_pts, err));
     }
   if(action == "reverse_sell")
     {
      if(!CloseByType(symbol, POSITION_TYPE_BUY, err))
         return(false);
      return(OpenMarket(symbol, ORDER_TYPE_SELL, lots, sl_pts, tp_pts, err));
     }

   err = "unknown action: " + action;
   return(false);
  }

//+------------------------------------------------------------------+
double NormalizeVolume(const string symbol, double lots, string &err)
  {
   if(lots <= 0)
     {
      err = "lots must be greater than 0";
      return(0);
     }
   if(lots > InpMaxLots)
     {
      Print("lots ", lots, " capped to InpMaxLots ", InpMaxLots);
      lots = InpMaxLots;
     }
   double vmin  = SymbolInfoDouble(symbol, SYMBOL_VOLUME_MIN);
   double vmax  = SymbolInfoDouble(symbol, SYMBOL_VOLUME_MAX);
   double vstep = SymbolInfoDouble(symbol, SYMBOL_VOLUME_STEP);
   if(vstep <= 0)
      vstep = 0.01;
   lots = MathFloor(lots / vstep + 1e-12) * vstep;
   if(lots < vmin)
     {
      err = "lots below broker minimum";
      return(0);
     }
   if(lots > vmax)
      lots = vmax;
   int digits = 2;
   if(vstep < 0.01)
      digits = 3;
   if(vstep < 0.001)
      digits = 4;
   return(NormalizeDouble(lots, digits));
  }

//+------------------------------------------------------------------+
bool SpreadOk(const string symbol, string &err)
  {
   if(InpMaxSpreadPoints <= 0)
      return(true);
   long spread = SymbolInfoInteger(symbol, SYMBOL_SPREAD);
   if(spread > InpMaxSpreadPoints)
     {
      err = "spread too wide";
      return(false);
     }
   return(true);
  }

//+------------------------------------------------------------------+
bool OpenMarket(const string symbol, const ENUM_ORDER_TYPE type,
                double lots, const double sl_pts, const double tp_pts, string &err)
  {
   lots = NormalizeVolume(symbol, lots, err);
   if(lots <= 0)
      return(false);
   if(!SpreadOk(symbol, err))
      return(false);

   ApplyFillingMode(symbol);

   MqlTick tick;
   if(!SymbolInfoTick(symbol, tick))
     {
      err = "no tick for " + symbol;
      return(false);
     }
   double price = (type == ORDER_TYPE_BUY) ? tick.ask : tick.bid;
   double point = SymbolInfoDouble(symbol, SYMBOL_POINT);
   int    digits = (int)SymbolInfoInteger(symbol, SYMBOL_DIGITS);
   double sl = 0.0, tp = 0.0;
   if(sl_pts > 0 && point > 0)
      sl = (type == ORDER_TYPE_BUY) ? price - sl_pts * point : price + sl_pts * point;
   if(tp_pts > 0 && point > 0)
      tp = (type == ORDER_TYPE_BUY) ? price + tp_pts * point : price - tp_pts * point;
   sl = sl > 0 ? NormalizeDouble(sl, digits) : 0.0;
   tp = tp > 0 ? NormalizeDouble(tp, digits) : 0.0;
   if(!StopsAreValid(symbol, price, sl, tp, err))
      return(false);

   if(InpDryRun)
     {
      Print("DRY RUN would ", EnumToString(type), " ", lots, " ", symbol,
            " at ", price, " sl=", sl, " tp=", tp);
      return(true);
     }

   bool ok = false;
   if(type == ORDER_TYPE_BUY)
      ok = Trade.Buy(lots, symbol, price, sl, tp, "local-json");
   else
      ok = Trade.Sell(lots, symbol, price, sl, tp, "local-json");
   if(!ok)
     {
      err = "order failed: " + IntegerToString(Trade.ResultRetcode()) + " " + Trade.ResultRetcodeDescription();
      return(false);
     }
   Print("Order placed, ticket=", Trade.ResultOrder());
   return(true);
  }

//+------------------------------------------------------------------+
bool CloseByType(const string symbol, const ENUM_POSITION_TYPE ptype, string &err)
  {
   ApplyFillingMode(symbol);
   int closed = 0;
   int failed = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(PositionGetString(POSITION_SYMBOL) != symbol)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      if((ENUM_POSITION_TYPE)PositionGetInteger(POSITION_TYPE) != ptype)
         continue;
      if(InpDryRun)
        {
         Print("DRY RUN would close ticket ", ticket, " ", symbol);
         closed++;
         continue;
        }
      if(Trade.PositionClose(ticket))
         closed++;
      else
        {
         failed++;
         Print("Close failed ticket ", ticket, " ", Trade.ResultRetcodeDescription());
        }
     }
   if(failed > 0)
     {
      err = "some positions failed to close";
      return(false);
     }
   Print("Close-by-type done, count=", closed, " dryRun=", InpDryRun);
   return(true);
  }

//+------------------------------------------------------------------+
bool CloseAllOnSymbol(const string symbol, string &err)
  {
   int closed = 0;
   int failed = 0;
   for(int i = PositionsTotal() - 1; i >= 0; i--)
     {
      ulong ticket = PositionGetTicket(i);
      if(ticket == 0)
         continue;
      if(StringLen(symbol) > 0 && PositionGetString(POSITION_SYMBOL) != symbol)
         continue;
      if((ulong)PositionGetInteger(POSITION_MAGIC) != InpMagic)
         continue;
      if(!InpDryRun)
         ApplyFillingMode(PositionGetString(POSITION_SYMBOL));
      if(InpDryRun)
        {
         Print("DRY RUN would close ticket ", ticket);
         closed++;
         continue;
        }
      if(Trade.PositionClose(ticket))
         closed++;
      else
        {
         failed++;
         Print("Close failed ticket ", ticket, " ", Trade.ResultRetcodeDescription());
        }
     }
   if(failed > 0)
     {
      err = "some positions failed to close";
      return(false);
     }
   Print("Close-all done, count=", closed, " dryRun=", InpDryRun);
   return(true);
  }
//+------------------------------------------------------------------+
