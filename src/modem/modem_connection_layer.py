import requests 
from password_utils import hash_password, calculate_ad
import urllib.parse
from dotenv import load_dotenv # remove this and change to a more secure system 
import os 

ZTE_API_BASE = '/goform/'

GET_CMD = 'goform_get_cmd_process'
SET_CMD = 'goform_set_cmd_process'

load_dotenv()
INNER_HASH = os.getenv("inner_hash") # change this to a better system (keyring)

class ModemConnection:

    def __init__(self, protocol:str, host:str, port:str):
        self.protocol = protocol 
        self.host = host 
        self.port = port  
        self.url = f"{protocol}://{host}:{port}"
        self.session = requests.Session()
        self.session.headers.update({"Referer" : f"{self.url}/index.html", "Host": f"{self.host}:{self.port}",
                                        "Accept":"Application/json,text/javascript, */*; q=0.01"})

    def get_device_version(self)-> dict:
        """
        gets the device version from the router 
        """
        params = {"isTest" : "false", "cmd" : "Language,cr_version,wa_inner_version","multi_data" : "1"}

        return self.session.get(self.url + ZTE_API_BASE + GET_CMD, params = params)

    def get_ld(self)-> dict:
        """
        gets the LD value from the router 
        """
        params = {"isTest" : "false","cmd" : "LD"}

        return self.session.get(self.url + ZTE_API_BASE + GET_CMD, params = params)

    def get_rd(self)-> dict:
        """
        gets the RD value from the router 
        """
        params = {"isTest" : "false","cmd" : "RD"}

        return self.session.get(self.url + ZTE_API_BASE + GET_CMD, params = params)

    def send_login_command(self, inner_hash: str, ld: str )-> dict:
            # Note that Origins is added as just in case 
            headers = { "Origin": self.url}
            # different from telexis github i would be storing the inner_hash and using it 
            password_hash = hash_password(inner_hash, ld)

            params = { "isTest": "false", "goformId": "LOGIN", "password": password_hash}

            return self.session.post(self.url + ZTE_API_BASE + SET_CMD, data=params, headers=headers)

    def get_battery_value(self)-> dict:

        params = {"isTest": "false","cmd": "battery_value"}
        
        return self.session.get(self.url + ZTE_API_BASE + GET_CMD, params = params)
    
    def get_battery_state(self)-> dict:

        params = {"multi_data": "1", "isTest" : "false","cmd" : "battery_charging,battery_vol_percent"} 
        
        return self.session.get(self.url + ZTE_API_BASE + GET_CMD, params = params)

    def check_login_status(self)-> dict:
        params = {"cmd" : "loginfo"}

        return self.session.get(self.url + ZTE_API_BASE + GET_CMD, params=params)

    
    def login(self, inner_hash: str)-> dict:

        resp = self.get_ld()

        ld = resp.json()['LD']

        resp =  self.send_login_command(inner_hash, ld)

        if ( result := resp.json()['result'] ) != '0':
            raise ZteModemException(f"Non-successful login result:{result}")
        else: 
            print(f"request:{result} - Login Sucessfull")
        

    def send_logout_command(self, ad: str)-> dict:
        headers = { "Origin": self.url}
        params = { "isTest": "false", "goformId": "LOGOUT", "AD": ad}

        return self.session.post(self.url + ZTE_API_BASE + SET_CMD, data=params, headers=headers)


    def logout(self):
        """
        logout closes the session with the modem, invalidating the session cookie.

        :return: non response from the mifi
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






# Exceptions

class ZteModemException(Exception):
    """Raise for my specific kind of exception"""









### testing as i am going this is just to learn 
mf_935 = ModemConnection("http", "192.168.0.1","80")

# def conv_get_login_status():
#     r = mf_935.check_login_status()

#     print(r.json())

# r = mf_935.login(INNER_HASH)

# conv_get_login_status()

# r = mf_935.logout()

# conv_get_login_status()
resp = mf_935.get_device_version()
print(resp.json())