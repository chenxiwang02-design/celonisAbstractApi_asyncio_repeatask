import requests
def http_call(url, verify=True):
    """
    Makes a GET request to the specified URL and returns the response text.
    :param url: The URL to send the GET request to.
    :param verify: Whether to verify SSL certificates (default True).
    :return: Response text from the URL.
    """
    proxies = {
        'http': 'http://sfl-hkg-prx-02.schaeffler.com:8080',
        'https': 'http://sfl-hkg-prx-02.schaeffler.com:8080'
    }
    response = requests.get(url, verify=verify, proxies=proxies)
    response.raise_for_status()  # Raise an error for bad status codes
    print(response)
    return response.content


url = 'https://wp804-kimi-oss-02.oss-cn-hangzhou.aliyuncs.com/f9f9a0a4-938d-4780-9816-7e17faff10a7%5Cjpg?Expires=1758799487&OSSAccessKeyId=LTAI5tKf3o2ocKJ3YBSy4k6s&Signature=ah8jv0HOs%2FpYfKiLbBOKtjW7CpE%3D'
result = http_call(url, verify=False)
print(result)