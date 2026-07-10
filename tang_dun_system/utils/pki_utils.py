# -*- coding: utf-8 -*-
# @Time: 2026/2/13 13:15
# @Author: XiangRui
# @Email: 2785220052@qq.com
# @File: pki_utils.py
# PKI证书工具（学生版：简化版非对称加密，模拟PKI流程）
import rsa
import base64
import uuid
from typing import Tuple, Optional

# 模拟CA证书库（小项目简化，实际用数据库存储）
CA_CERT_DB = {}


def generate_pki_cert(user_id: int) -> Tuple[str, str]:
    """
    生成PKI证书（模拟：RSA非对称加密+证书编号）
    :param user_id: 用户ID
    :return: (公钥字符串, 证书编号)
    """
    try:
        # 生成RSA密钥对（1024位，学生版简化）
        (pubkey, privkey) = rsa.newkeys(1024)

        # 序列化公钥
        pubkey_str = pubkey.save_pkcs1().decode('utf-8')

        # 生成证书编号
        cert_id = str(uuid.uuid4())

        # 模拟CA签发证书（存储公钥+用户ID）
        CA_CERT_DB[cert_id] = {
            "user_id": user_id,
            "pubkey": pubkey_str,
            "cert_id": cert_id,
            "status": "valid"  # 证书状态：valid/invalid
        }

        print(f"✅ 用户{user_id}的PKI证书生成成功，证书编号：{cert_id}")
        return pubkey_str, cert_id
    except Exception as e:
        print(f"❌ 生成PKI证书失败：{str(e)}")
        return "", ""


def verify_pki_cert(cert_id: str, user_id: int) -> bool:
    """
    验证PKI证书有效性
    :param cert_id: 证书编号
    :param user_id: 用户ID
    :return: 验证结果
    """
    try:
        # 检查证书是否存在且有效
        if cert_id not in CA_CERT_DB:
            return False
        cert_info = CA_CERT_DB[cert_id]
        if cert_info["user_id"] != user_id or cert_info["status"] != "valid":
            return False
        return True
    except Exception as e:
        print(f"❌ 验证PKI证书失败：{str(e)}")
        return False


def encrypt_data(data: str, pubkey_str: str) -> Optional[str]:
    """
    用公钥加密数据（模拟PKI加密）
    :param data: 待加密字符串
    :param pubkey_str: 公钥字符串
    :return: 加密后的base64字符串/None
    """
    try:
        # 反序列化公钥
        pubkey = rsa.PublicKey.load_pkcs1(pubkey_str.encode('utf-8'))
        # 加密数据
        encrypted = rsa.encrypt(data.encode('utf-8'), pubkey)
        # 转base64方便传输
        return base64.b64encode(encrypted).decode('utf-8')
    except Exception as e:
        print(f"❌ 数据加密失败：{str(e)}")
        return None


def decrypt_data(encrypted_data: str, privkey_str: str) -> Optional[str]:
    """
    用私钥解密数据（模拟PKI解密）
    :param encrypted_data: 加密后的base64字符串
    :param privkey_str: 私钥字符串
    :return: 解密后的字符串/None
    """
    try:
        # 反序列化私钥
        privkey = rsa.PrivateKey.load_pkcs1(privkey_str.encode('utf-8'))
        # 解码base64
        encrypted = base64.b64decode(encrypted_data.encode('utf-8'))
        # 解密数据
        decrypted = rsa.decrypt(encrypted, privkey)
        return decrypted.decode('utf-8')
    except Exception as e:
        print(f"❌ 数据解密失败：{str(e)}")
        return None