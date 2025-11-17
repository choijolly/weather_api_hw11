# Basic Path
import os
source = os.environ.get('SOURCE', r"C:\Users\keanu\Documents\smre2")  # 'postgres'  # 'localhost'
import sys
sys.path.append(source)

import psycopg2
import datetime as datetime
import json
import pandas as pd
import requests
import urllib
from urllib.parse import urlencode, unquote, quote_plus
from urllib.request import urlopen

from Tool import db as db
from Tool import util as ut
import sysparam as pa

pd.set_option('display.width', 5000)
pd.set_option('display.max_rows', 5000)
pd.set_option('display.max_columns', 5000)

# 자라섬: 34.69, 126.19

# ECMWF Grid
# 34.2 ~ 35.1
# 125.7 ~ 126.6


Key='555984da322549c4aefbc098fd54609b'
HourlyForecast='/forecast/hourly'
HourlyHistory='/history/hourly'
HourlyPresent='/current'
BasicUrl='https://api.weatherbit.io/v2.0'
Hours = 48



def ForecastCollector(PreNow):
    print(PreNow)

    CoordiPath = os.path.join(pa.DataBase, 'CSV', 'Coordi.csv')
    Coordi = pd.read_csv(CoordiPath)

    m = 1
    Vault = []
    for i in range(0,len(Coordi)):
        LAT = Coordi.loc[i, 'latitude']
        LNG = Coordi.loc[i,'longitude']

        # PlayGround
        params = '?' + urlencode({quote_plus("lat"): str(LAT),
                                  quote_plus("lon"): str(LNG),
                                  quote_plus("key"): Key,
                                  quote_plus("tp"): 'hourly',
                                  quote_plus("hours"): str(Hours)})

        FinalURL = BasicUrl + HourlyForecast + unquote(params)
        req = urllib.request.Request(FinalURL)

        response_body = urlopen(req).read()
        data = json.loads(response_body)  # convert bytes data to json data print(data)

        DF = pd.DataFrame.from_dict(data['data'])
        del DF['ts']

        DF2 = DF[['timestamp_local','wind_gust_spd','wind_spd','wind_dir','temp','app_temp','pop','precip',
                  'slp','pres','dewpt', 'rh', 'clouds_low', 'clouds_mid', 'clouds_hi', 'clouds',
                  'uv', 'dhi', 'dni', 'ghi', 'solar_rad','vis','ozone']]

        # Target
        DF2 = DF2.assign(target = pd.to_datetime(DF2["timestamp_local"], format='%Y-%m-%dT%H:%M:%S', utc=False))
        del DF['timestamp_local']

        DF2.loc[0:len(DF2), 'temp'] = DF2.loc[0:len(DF2), 'temp'] + 273.15
        DF2.loc[0:len(DF2), 'app_temp'] = DF2.loc[0:len(DF2), 'app_temp'] + 273.15

        # Issue
        DF2=DF2.assign(issue=PreNow)

        # Horizon
        #horizon = DF2['target'] - DF2['issue']
        #DF2 = DF2.assign(horizon=horizon.dt.total_seconds() / 3600)
        # DF2 = DF2.assign(horizon=DF2['horizon'].astype('int'))
        DF2 = DF2.assign(rh=DF2['rh'].astype('int'))
        DF2 = DF2.assign(clouds_low=DF2['clouds_low'].astype('int'))
        DF2 = DF2.assign(clouds_mid=DF2['clouds_mid'].astype('int'))
        DF2 = DF2.assign(clouds_hi=DF2['clouds_hi'].astype('int'))
        DF2 = DF2.assign(clouds=DF2['clouds'].astype('int'))
        DF2 = DF2.assign(pop=DF2['pop'].astype('int'))
        DF2 = DF2.assign(wind_dir=DF2['wind_dir'].astype('int'))

        DF2 = DF2.assign(lat=LAT)
        DF2 = DF2.assign(lng=LNG)

        if pa.Docker != 'Yes':
            print(m, LAT, LNG, PreNow, len(DF2))
            m = m + 1

        Vault.append(DF2)

    Data = pd.concat(Vault, ignore_index=True)

    Data=Data[pa.WBForecastColumn]
    Data = Data.sort_values(by=['lng', 'lat', 'issue', 'target'], ascending=[True, True, False, False])
    Data = ut.DataMorphology(Data)

    print(PreNow, len(Data))

    ## DB Upload
    db.UploadManager(Data, PreNow, PreNow, 'WFOR','issue', 48*(400+400+436+11))

    return Data







# StartTime: pd.Timestamp(year=2022, month=7, day=20, hour=0)
# EndTime: 23
# EndTime2: + 1 day
def HistoryCollector(Start_Time, End_Time):

    End_Time2 = End_Time + datetime.timedelta(hours=1)

    CoordiPath = os.path.join(pa.DataBase, 'CSV', 'Coordi.csv')
    Coordi = pd.read_csv(CoordiPath)

    m = 1
    Vault = []
    for i in range(0,len(Coordi)):
        LAT = Coordi.loc[i, 'latitude']
        LNG = Coordi.loc[i,'longitude']

        # PlayGround
        params = '?' + urlencode({quote_plus("lat"): str(LAT),
                                  quote_plus("lon"): str(LNG),
                                  quote_plus("key"): Key,
                                  quote_plus("units"): 'M',
                                  quote_plus("start_date"): Start_Time.strftime("%Y-%m-%d:%H"),
                                  quote_plus("end_date"): End_Time2.strftime("%Y-%m-%d:%H"),
                                  quote_plus("tz"): 'local'})

        FinalURL = BasicUrl + HourlyHistory + unquote(params)
        req = urllib.request.Request(FinalURL)

        response_body = urlopen(req).read()
        data = json.loads(response_body)  # convert bytes data to json data print(data)

        DF = pd.DataFrame.from_dict(data['data'])
        DF2 = DF[['timestamp_local', 'wind_spd', 'wind_dir', 'temp', 'app_temp',
                  'precip', 'slp', 'pres','dewpt', 'rh',
                  'clouds', 'uv', 'dhi', 'dni', 'ghi', 'solar_rad', 'vis']]

        # Target
        DF2 = DF2.assign(target=pd.to_datetime(DF2["timestamp_local"], format='%Y-%m-%dT%H:%M:%S', utc=False))
        DF2 = DF2.fillna(value=-9999)
        del DF2['timestamp_local']

        DF2 = DF2.assign(lat=LAT)
        DF2 = DF2.assign(lng=LNG)

        if pa.Docker != 'Yes':
            print(m, LAT, LNG, Start_Time, End_Time, len(DF2))
            m = m + 1

        Vault.append(DF2)

    Data = pd.concat(Vault, ignore_index=True)

    Data = Data[pa.WBHistoryColumn]
    Data = Data.sort_values(by=['lng', 'lat','target'], ascending=[True, True, False])
    Data = ut.DataMorphology(Data)


    print(Start_Time, End_Time, len(Data))

    ## DB Upload
    TimeDiff = End_Time-Start_Time
    Gap = TimeDiff.total_seconds()/3600.0 + 1

    db.UploadManager(Data, Start_Time, End_Time, 'WOBS','target',Gap*(400+400+436+11))

    return Data





def CheckNenter():
    Type = 'WOBS'
    Content='target'
    NRows = 24* (400+400+436+11)
    DataRows = 0

    stop=0
    StartTime = pd.Timestamp(year=2022, month=1, day=1, hour=0)
    dti = pd.date_range(StartTime, periods=270, freq="1D")

    for d in dti:

        count = 1
        while 1:

            clean = 1
            count = count + 1
            try:

                EndTime = d + datetime.timedelta(hours=23)
                print(StartTime, EndTime)

                Ideal = pa.Ideal[Type]
                DBNAME = pa.DBNAME[Type]



                # DB Info DB name, Data File, Data Column
                conn = psycopg2.connect(host=pa.host, dbname=pa.dbname, user=pa.user, password=pa.password,
                                        port=pa.port)









                # Check with issue time
                cur = conn.cursor()
                cur.execute(db.Existing(DBNAME, Content, StartTime, EndTime))
                Exists = cur.fetchone()[0]

                if Exists == True:
                    cur = conn.cursor()
                    cur.execute(db.Counting(DBNAME, Content, StartTime, EndTime))
                    NumberOfRows = cur.fetchone()[0]

                    if NumberOfRows == Ideal:  # Perfect case
                        cur = conn.cursor()
                        cur.execute(db.NullTesting(DBNAME, Content, StartTime, EndTime))
                        NullCheck = cur.fetchone()[0]

                        # There is null
                        if NullCheck == True:
                            ORDER = "DELETE"  # There are null values
                            print(ORDER, Ideal, NumberOfRows, DataRows, NRows,
                                  "There are null data, so please delete old data and insert new one.")

                        else:
                            ORDER = "PASS"
                            print(ORDER, Ideal, NumberOfRows, DataRows, NRows,
                                  "Ideal Case. The length of new and old data are equal and good.")


                    elif NumberOfRows == NRows:  # Intention Case, so it is not bad
                        cur = conn.cursor()
                        cur.execute(db.NullTesting(DBNAME, Content, StartTime, EndTime))
                        NullCheck = cur.fetchone()[0]

                        # There is null
                        if NullCheck == True:
                            ORDER = "DELETE"  # There are null values
                            print(ORDER, Ideal, NumberOfRows, DataRows, NRows,
                                  "There are null data, so please delete old data and insert new one.")

                        else:
                            ORDER = "PASS"
                            print(ORDER, Ideal, NumberOfRows, DataRows, NRows,
                                  "Perfect Case. The length of new and old data are equal and good.")


                    elif DataRows == Ideal:  # Input is perfect
                        ORDER = "DELETE"
                        print(ORDER, Ideal, NumberOfRows, DataRows, NRows,
                              "New data is ideal, so just delete old one and insert new one.")


                    elif (NumberOfRows < DataRows) & (DataRows == NRows):
                        ORDER = "DELETE"
                        print(ORDER, Ideal, NumberOfRows, DataRows, NRows, "New one is better.")

                    else:
                        ORDER = "PASS"
                        print(ORDER, Ideal, NumberOfRows, DataRows, NRows, "This is a rare case. Do nothing")


                elif Exists == False:
                    ORDER = "DELETE"  # There is no data
                    print(ORDER, Ideal, DataRows, NRows,
                          "There is no data, so please insert the new data regardless of its length.")

                else:
                    ORDER = "PASS"  # Please go safely

                conn.commit()
                cur.close()
                conn.close()



                if ORDER == "DELETE":
                    HistoryCollector(StartTime, EndTime)


                StartTime= d+datetime.timedelta(days=1)


            except Exception as err:
                clean = 0

                print(err)
                if str(err) == 'HTTP Error 429: ':
                    print("You used all available downloads.")

                elif str(err)=='HTTP Error 400: Bad Request':
                    print("You are looking at too far future.")

                else:
                    print('----- There is an error, please try again later. ----')

                stop = 1
                break

            if (clean == 1) | (count > 10):
                break

        if stop ==1:
            break

    return []





if __name__ == '__main__':
    # CheckNenter()





    # #
    # # Forecast
    # PreNow = datetime.datetime.today() + datetime.timedelta(hours=pa.AddTime)
    # PreNow = PreNow.replace(second=0, minute=0, microsecond=0)  # Cleaning up
    # ForecastCollector(PreNow)
    #



    # History

    stop=0
    #PreNow = datetime.datetime.today() + datetime.timedelta(hours=pa.AddTime) - datetime.timedelta(days=1)
    #PreNow = PreNow.replace(hour=0, second=0, minute=0, microsecond=0)  # Cleaning up
    StartTime = pd.Timestamp(year=2022, month=11, day=26, hour=0) # 20~11/22 is good
    dti = pd.date_range(StartTime, periods=10, freq="1D")
    for d in dti:

        count = 1
        while 1:

            clean = 1
            count = count + 1
            try:
                EndTime = d + datetime.timedelta(hours=23)
                print(StartTime, EndTime)
                HistoryCollector(StartTime, EndTime)
                StartTime= d+datetime.timedelta(days=1)


            except Exception as err:
                clean = 0

                print(err)
                if str(err)[0]=='H':
                    stop=1
                    break
                else:
                    print('----- There is an error, please try again later. ----')

            if (clean == 1) | (count > 10):
                break

        if stop ==1:
            break





    #
    # stop=0
    # StartTime = pd.Timestamp(year=2022, month=1, day=20, hour=0)
    # dti = pd.date_range(StartTime, periods=210, freq="1D")
    # for d in dti:
    #
    #     count = 1
    #     while 1:
    #
    #         clean = 1
    #         count = count + 1
    #         try:
    #             EndTime = d + datetime.timedelta(hours=23)
    #             print(d, EndTime)
    #             HistoryCollector(d, EndTime)
    #
    #         except Exception as err:
    #             clean = 0
    #
    #             print(err)
    #             if str(err)[0]=='H':
    #                 stop=1
    #                 break
    #             else:
    #                 print('----- There is an error, please try again later. ----')
    #
    #         if (clean == 1) | (count > 10):
    #             break
    #
    #     if stop ==1:
    #         break







