import requests 
from password_utils import hash_password, calculate_ad
import urllib.parse
from dotenv import load_dotenv # remove this and change to a more secure system 
import os 
from jsonpath_ng.ext import parse

ZTE_API_BASE = '/goform/'

GET_CMD = 'goform_get_cmd_process'
SET_CMD = 'goform_set_cmd_process'

load_dotenv()
inner_hash = os.getenv("inner_hash") # change this to a better system (keyring)

class ModemConnection:

    def __init__(self, protocol, host, port, username, password):
        self.protocol = protocol 
        self.host = host 
        self.port = port 
        self.username = username 
        self.password = password 
        self.url = f"{protocol}://{host}:{port}"
        self.cookie = '' #  change it to requests.session() but need to read up on it first 

    def get_device_version(self):
        """
        gets the device version from the router 
        """
        headers = {"Referer" : f"{self.url}/index.html", "Host": f"{self.host}:{self.port}","Accept":"Application/json,text/javascript, */*; q=0.01"}
        params = {"isTest" : "false", "cmd" : "Language,cr_version,wa_inner_version","multi_data" : "1"}

        return requests.get(self.url + ZTE_API_BASE + GET_CMD, params = params, headers = headers)

    def get_ld(self):
        """
        gets the LD value from the router 
        """
        headers = {"Referer" : f"{self.url}/index.html", "Host": f"{self.host}:{self.port}","Accept":"Application/json,text/javascript, */*; q=0.01"}
        params = {"isTest" : "false","cmd" : "LD"}

        return requests.get(self.url + ZTE_API_BASE + GET_CMD, params = params, headers = headers)

    def get_rd(self):
        """
        gets the RD value from the router 
        """
        headers = {"Referer" : f"{self.url}/index.html", "Host": f"{self.host}:{self.port}","Accept":"Application/json,text/javascript, */*; q=0.01"}
        params = {"isTest" : "false","cmd" : "RD"}

        return requests.get(self.url + ZTE_API_BASE + GET_CMD, params = params, headers = headers)

    def send_login_command(self, inner_hash, ld):
            # Note that Origins is added as just in case 
            headers = { "Origin": self.url, "Referer": self.url + "/index.html", "Host": self.host + ":" + self.port, "Accept": "application/json, text/javascript, */*; q=0.01" }
            # different from telexis github i would be storing the inner_hash and using it 
            password_hash = hash_password(inner_hash, ld)

            params = { "isTest": "false", "goformId": "LOGIN", "password": password_hash}

            return requests.post(self.url + ZTE_API_BASE + SET_CMD, data=params, headers=headers)

    def get_battery_value(self):
        headers = {"Referer": self.url + "/index.html", "Host": self.host + ":" + self.port, "Accept": "application/json, text/javascript, */*; q=0.01" }

        params = {"isTest": "false","cmd": "battery_value"}
        
        return requests.get(self.url + ZTE_API_BASE + GET_CMD, params = params, headers = headers)
    
    def get_battery_state(self):
        headers = {"Referer": self.url + "/index.html", "Host": self.host + ":" + self.port, "Accept": "application/json, text/javascript, */*; q=0.01" }

        params = {"multi_data": "1", "isTest" : "false","cmd" : "battery_charging,battery_vol_percent"} 
        
        return requests.get(self.url + ZTE_API_BASE + GET_CMD, params = params, headers = headers)

    def check_login_status(self):
        headers = { "Referer": self.url + "/index.html", "Host": self.host + ":" + self.port, "Accept": "application/json, text/javascript, */*; q=0.01", "Cookie": self.cookie }
        params = {"cmd" : "loginfo"}

        return requests.get(self.url + ZTE_API_BASE + GET_CMD, params=params, headers=headers)

    
    def login(self):

        resp = self.get_ld()

        ld = resp.json()['LD']

        resp =  self.send_login_command(inner_hash, ld)

        if ( result := resp.json()['result'] ) != '0':
            raise ZteModemException("Non-successful login result: ", result)
        else: 
            print(f"request:{result} - Login Sucessfull")
        
        # still researching this 
        # cookieHeader = resp.headers.get("Set-Cookie")

        # pattern = re.compile('stok\=\".*\"')

        # _LOGGER.debug('login: cookieHeader: %s', str(cookieHeader))

        # result = pattern.search(cookieHeader)
        
        # self.cookie = result.group(0)
        # _LOGGER.debug('login: cookie: %s', str(self.cookie))

    def send_logout_command(self, ad):
        headers = { "Origin": self.url, "Referer": self.url + "/index.html", "Host": self.host + ":" + self.port, "Accept": "application/json, text/javascript, */*; q=0.01" }
        params = { "isTest": "false", "goformId": "LOGOUT", "AD": ad}

        return requests.post(self.url + ZTE_API_BASE + SET_CMD, data=params, headers=headers)


    def logout(self):
        """
        logout closes the session with the modem, invalidating the session cookie.

        :return: a json payload containing "result": "success" in case of a successful logout.
        """
        resp = self.get_device_version()

        
        cr_version = resp.json()['cr_version']
        wa_inner_version = resp.json()['wa_inner_version']

        resp = self.get_rd()

        rd = resp.json()['RD']
       
        ad = calculate_ad(cr_version, wa_inner_version, rd)

        resp = self.send_logout_command(ad)

        resp = self.check_login_status()

        if  resp.json()['loginfo']  == 'ok':
            print("Logout Unsucessfull: ")
        else: 
            print(f"Logout Sucessfull")





    # need to check the function below out 
    # def manageSession(self):
    #     loginStatus = self.checkLoginStatus()

    #     # If there isn't a valid session, try to login:
    #     if loginStatus.json()['user'] == '':
    #         self.login()
    #         loginStatus = self.checkLoginStatus()

    #     if loginStatus.json()['user'] != self.username:
    #         raise ZteModemException("Unsucessful login or modem busy with another user.")

# Exceptions

class ZteModemException(Exception):
    """Raise for my specific kind of exception"""








if __name__ = "__main__":
### testing as i am going this is just to learn 
mf_935 = ModemConnection("http", "192.168.0.1","80","username","password")

# def conv_get_login_status():
#     r = mf_935.check_login_status()

#     print(r.json())

# r = mf_935.login()

# conv_get_login_status()

# r = mf_935.logout()

# conv_get_login_status()
