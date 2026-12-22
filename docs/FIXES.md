# 修复项目详细说明

本文档逐项说明工具会修改哪些系统设置、存在哪些风险与副作用，以及如何恢复。建议在执行前先创建一个**系统还原点**。

> 风险等级说明：
> - **低**：主要影响打印机共享功能本身，安全影响很小。
> - **中**：会放宽部分访问控制或加密要求，降低局域网安全基线，建议仅在可信网络临时使用。
> - **高**：会明显降低系统安全性，默认不勾选，非必要不要使用。

## 总览

| # | 修复项 | 风险 | 是否默认勾选 | 需要重启 |
|---|--------|------|--------------|----------|
| 1 | 启用 Guest 账户 | 中 | 是 | 否 |
| 2 | 配置防火墙规则 | 低 | 是 | 否 |
| 3 | 开放 LPR/LPD 端口 | 低 | 是 | 否 |
| 4 | 注册表安全设置 | 中 | 是 | 部分需要 |
| 5 | 打印机注册表配置 | 中 | 是 | 是 |
| 6 | 关闭 Defender 防火墙 | 高 | **否** | 是 |
| 7 | 设置网络为专用 | 低 | 是 | 否 |
| 8 | 启用 SMB1 协议 | 中 | 是 | 是 |
| 9 | 安装 LPD 打印服务 | 低 | 是 | 是 |
| 10 | 配置系统服务 | 低 | 是 | 否 |
| 11 | 修复网络访问权限 | 中 | 是 | 是 |
| 12 | 禁用隐藏共享 | 低 | 是 | 否 |
| 13 | 刷新组策略 | 低 | 是 | 否 |
| 14 | 重启打印后台服务 | 低 | 是 | 否 |

> 「一键修复全部」会执行全部 14 项（包括默认未勾选的「关闭 Defender 防火墙」），执行前会弹出安全确认对话框；如果只想修复部分项目，请使用「修复选中项目」。

---

## 1. 启用 Guest 账户（中风险）

**目的**：解决匿名访问、来宾共享被拒绝的问题。

**执行的改动**：

- `net user guest /active:yes`：启用 Guest 账户。
- `net user guest ""`：清空 Guest 账户密码。
- 写入注册表：
  - `HKLM\SYSTEM\CurrentControlSet\Control\Lsa\ForceGuest = 1`
  - `HKLM\SYSTEM\ControlSet001\Control\Lsa\ForceGuest = 1`

**风险 / 副作用**：任何能访问该网络的设备都可能以来宾身份访问共享资源。

**恢复**：

```powershell
net user guest /active:no
```

---

## 2. 配置防火墙规则（低风险）

**目的**：允许 Windows 防火墙放行「文件和打印机共享」与「网络发现」。

**执行的改动**（同时尝试中文与英文规则组名）：

```powershell
netsh advfirewall firewall set rule group="文件和打印机共享" new enable=yes
netsh advfirewall firewall set rule group="网络发现" new enable=yes
```

**风险 / 副作用**：仅在当前网络配置文件下放行局域网共享相关规则，风险较低。

**恢复**：将上面命令中的 `enable=yes` 改为 `enable=no`。

---

## 3. 开放 LPR/LPD 端口（低风险）

**目的**：允许其他电脑通过 LPR/LPD 协议访问本机共享打印机。

**执行的改动**：

```powershell
netsh advfirewall firewall add rule name="LPR Port" dir=in action=allow protocol=TCP localport=515
netsh advfirewall firewall add rule name="LPD Port" dir=in action=allow protocol=TCP localport=721-731
```

**恢复**：

```powershell
netsh advfirewall firewall delete rule name="LPR Port"
netsh advfirewall firewall delete rule name="LPD Port"
```

---

## 4. 注册表安全设置（中风险）

**目的**：放宽 Windows 10/11 的 SMB、NTLM 与匿名访问限制，解决 `0x80004005`、`0x80070043` 等局域网访问错误。

**执行的改动**（全部为 `REG_DWORD`，除注明外）：

| 注册表路径 | 值名称 | 写入值 |
|------------|--------|--------|
| `HKLM\SYSTEM\CurrentControlSet\Control\Lsa` | `LimitBlankPasswordUse` | `0` |
| `HKLM\SYSTEM\ControlSet001\Control\Lsa` | `LimitBlankPasswordUse` | `0` |
| `HKLM\SYSTEM\CurrentControlSet\Control\Lsa` | `ForceGuest` | `1` |
| `HKLM\SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters` | `AllowInsecureGuestAuth` | `1` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows\LanmanWorkstation` | `AllowInsecureGuestAuth` | `1` |
| `HKLM\SYSTEM\CurrentControlSet\Control\Lsa` | `restrictanonymoussam` | `0` |
| `HKLM\SYSTEM\CurrentControlSet\Control\Lsa\MSV1_0` | `LmCompatibilityLevel` | `1` |
| `HKLM\SYSTEM\CurrentControlSet\Control\Lsa` | `everyoneincludesanonymous` | `1` |
| `HKLM\SYSTEM\CurrentControlSet\Control\Lsa` | `NoLmHash` | `0` |
| `HKLM\SYSTEM\CurrentControlSet\Services\WebClient\Parameters` | `BasicAuthLevel` | `2` |
| `HKLM\SYSTEM\CurrentControlSet\Services\LanmanServer\Parameters` | `restrictnullsessaccess` | `0` |
| `HKLM\SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters` | `RequireSecuritySignature` | `0` |
| `HKLM\SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters` | `EnableForcedLogoff` | `0` |
| `HKLM\SYSTEM\ControlSet001\Control\Lsa` | `EveryoneIncludesAnonymous` | `1` |
| `HKLM\SYSTEM\ControlSet001\Control\Lsa` | `RestrictAnonymousSAM` | `0` |
| `HKLM\SYSTEM\ControlSet001\Control\Lsa` | `RestrictAnonymous` | `0` |
| `HKLM\SYSTEM\ControlSet001\Control\Lsa\MSV1_0` | `NtlmMinClientSec` | `0` |
| `HKLM\SYSTEM\ControlSet001\Control\Lsa\MSV1_0` | `NtlmMinServerSec` | `0` |
| `HKLM\SYSTEM\ControlSet001\Control\Lsa\MSV1_0` | `RestrictReceivingNTLMTraffic` | `1` |
| `HKLM\SYSTEM\ControlSet001\Services\NetBT\Parameters` | `UseNewSmb` | `1` |
| `HKCU\Software\Microsoft\Windows\CurrentVersion\Explorer\Advanced` | `SharingWizardOn` | `0` |
| `HKLM\SYSTEM\CurrentControlSet\Services\NetBT\Parameters` | `EnableLMHOSTS` | `1` |
| `HKLM\SYSTEM\ControlSet001\Services\NetBT\Parameters` | `TransportBindName`（`REG_SZ`） | `\Device\` |

**风险 / 副作用**：允许不安全的来宾登录、允许匿名访问、放宽 SMB 签名与 NTLM 安全要求，可能被局域网内攻击者利用。

**恢复**：优先使用系统还原点。也可以手动将上述值改回默认值，或在「本地安全策略」中恢复默认安全设置。常见的几项：

```powershell
reg add "HKLM\SYSTEM\CurrentControlSet\Services\LanmanWorkstation\Parameters" /v AllowInsecureGuestAuth /t REG_DWORD /d 0 /f
reg add "HKLM\SYSTEM\ControlSet001\Control\Lsa" /v RestrictAnonymous /t REG_DWORD /d 1 /f
reg add "HKLM\SYSTEM\ControlSet001\Control\Lsa" /v EveryoneIncludesAnonymous /t REG_DWORD /d 0 /f
```

---

## 5. 打印机注册表配置（中风险）

**目的**：解决 `0x0000011b`、`709` 等共享打印机连接错误，允许非管理员安装打印驱动，并关闭驱动安装时的 Windows Update 搜索。

**执行的改动**（全部为 `REG_DWORD`）：

| 注册表路径 | 值名称 | 写入值 |
|------------|--------|--------|
| `HKLM\SYSTEM\CurrentControlSet\Control\Print` | `RpcAuthnLevelPrivacyEnabled` | `0` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint` | `RestrictDriverInstallationToAdministrators` | `0` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint` | `NoWarningNoElevationOnInstall` | `0` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint` | `UpdatePromptSettings` | `0` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\RPC` | `RpcUseNamedPipeProtocol` | `1` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\RPC` | `RpcProtocols` | `0x7` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\RPC` | `ForceKerberosForRpc` | `1` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching` | `DriverUpdateWizardWuSearchEnabled` | `0` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching` | `SearchOrderConfig` | `0` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching` | `DontSearchWindowsUpdate` | `1` |
| `HKLM\SOFTWARE\Policies\Microsoft\Windows\DriverSearching` | `DontPromptForWindowsUpdate` | `1` |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching` | `DriverUpdateWizardWuSearchEnabled` | `0` |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching` | `SearchOrderConfig` | `0` |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching` | `DontSearchWindowsUpdate` | `1` |
| `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\DriverSearching` | `DontPromptForWindowsUpdate` | `1` |

**风险 / 副作用**：`RestrictDriverInstallationToAdministrators = 0` 与 `RpcAuthnLevelPrivacyEnabled = 0` 会降低针对 PrintNightmare 类漏洞的缓解措施，建议仅在可信局域网临时使用，修复后改回 `1` 或删除对应策略值。

**恢复**：

```powershell
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Print" /v RpcAuthnLevelPrivacyEnabled /t REG_DWORD /d 1 /f
reg add "HKLM\SOFTWARE\Policies\Microsoft\Windows NT\Printers\PointAndPrint" /v RestrictDriverInstallationToAdministrators /t REG_DWORD /d 1 /f
```

---

## 6. 关闭 Defender 防火墙（高风险，默认不勾选）

**目的**：在防火墙策略异常、规则不生效时临时关闭防火墙以排查问题。

**执行的改动**：

```powershell
netsh advfirewall set allprofiles state off
```

并写入注册表（`StandardProfile`、`PublicProfile`、`DomainProfile` 下的 `EnableFirewall = 0`、`DoNotAllowExceptions = 0`、`DisableNotifications = 0`）：

```text
HKLM\SYSTEM\ControlSet001\Services\SharedAccess\Parameters\FirewallPolicy\<Profile>\
```

**风险 / 副作用**：系统将完全暴露在局域网中，**通常不需要执行此项**——「配置防火墙规则」已经放行了共享所需端口。

**恢复**：

```powershell
netsh advfirewall set allprofiles state on
```

---

## 7. 设置网络为专用（低风险）

**目的**：让 Windows 将当前网络识别为「专用网络」，从而允许网络发现和文件 / 打印机共享。

**执行的改动**：

- 遍历 `HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion\NetworkList\Profiles\*`，将每个网络配置的 `Category` 设为 `1`（专用网络）。
- `HKLM\SYSTEM\CurrentControlSet\Control\Network\NetworkLocationWizard\HideWizard = 1`。

**风险 / 副作用**：原本设置为「公用网络」的网络（例如咖啡馆 Wi-Fi）也会被改成专用网络，导致该网络下更容易被其他设备发现。

**恢复**：在「设置 → 网络和 Internet → 属性」中将不再信任的网络改回「公用网络」。

---

## 8. 启用 SMB1 协议（中风险）

**目的**：兼容只支持 SMBv1 的旧系统（如 Windows XP / 部分旧 NAS / 旧打印机）。

**执行的改动**：

```powershell
DISM /Online /Enable-Feature /FeatureName:SMB1Protocol /all /norestart
```

**风险 / 副作用**：SMB1 是已被弃用的老旧协议，存在已知安全漏洞（如 EternalBlue），**仅在确有旧设备兼容需求时启用**。

**恢复**：

```powershell
DISM /Online /Disable-Feature /FeatureName:SMB1Protocol /norestart
```

---

## 9. 安装 LPD 打印服务（低风险）

**目的**：安装 LPD / LPR 打印服务组件，便于通过 LPR 方式共享打印机。

**执行的改动**：

```powershell
dism /online /enable-feature /featurename:"Printing-Foundation-Features" /all /norestart
dism /online /enable-feature /featurename:"Printing-Foundation-LPDPrintService" /all /norestart
dism /online /enable-feature /featurename:"Printing-Foundation-LPRPortMonitor" /all /norestart
dism /online /enable-feature /featurename:"Printing-Foundation-InternetPrinting-Client" /all /norestart
```

**恢复**：将上述命令中的 `enable-feature` 改为 `disable-feature` 后执行。

---

## 10. 配置系统服务（低风险）

**目的**：启动局域网发现与共享相关的系统服务，并开启 NetBIOS over TCP/IP。

**执行的改动**：

- 将 `Browser`、`FDResPub`、`SSDPSRV`、`upnphost` 设为自动启动并立即启动。
- 将 `Netlogon` 设为手动启动（`demand`）。
- 写入注册表：
  - `HKLM\SYSTEM\CurrentControlSet\Services\Browser\Parameters\MaintainServerList = "Auto"`（`REG_SZ`）
  - `HKLM\SYSTEM\CurrentControlSet\Services\Browser\Parameters\IsDomainMaster = "FALSE"`（`REG_SZ`）
  - `HKLM\SYSTEM\CurrentControlSet\Services\NetBT\Parameters\Interfaces\*\NetbiosOptions = 0`

**风险 / 副作用**：服务常驻会略微增加资源占用；在部分系统中 `Browser` 服务可能已被弃用。

**恢复**：在「服务」管理器中将上述服务恢复为系统默认启动类型（通常为手动或禁用）。

---

## 11. 修复网络访问权限（中风险）

**目的**：清空「拒绝从网络访问此计算机」策略，并允许常用账户组从网络登录。

**执行的改动**：生成临时安全模板并通过 `secedit /configure` 应用：

```ini
[Unicode]
Unicode=yes
[Version]
signature="$CHICAGO$"
Revision=1
[Privilege Rights]
sedenynetworklogonright =
senetworklogonright = Everyone,Administrators,Users,Power Users,Backup Operators,guest
```

**风险 / 副作用**：允许 `guest` 与 `Everyone` 拥有网络登录权限，降低了访问控制强度。

**恢复**：在「本地安全策略 → 本地策略 → 用户权限分配」中恢复「拒绝从网络访问此计算机」与「从网络访问此计算机」的默认设置，或使用系统还原点。

---

## 12. 禁用隐藏共享（低风险）

**目的**：禁用 `C$`、`D$`、`Admin$` 等默认管理共享，清理空会话管道并加快网络访问速度。

**执行的改动**：

- 写入 `AutoShareServer = 0`、`AutoShareWks = 0`（`ControlSet001` 与 `CurrentControlSet` 下的 `LanmanServer\Parameters`）。
- 删除以下注册表值：
  - `HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters\NullSessionPipes`
  - `HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters\SMB1`
  - `HKLM\SYSTEM\ControlSet001\Services\LanmanServer\Parameters\SMB2`
  - `HKLM\SYSTEM\ControlSet001\Services\NetBT\Parameters\SMBDeviceEnabled`
  - `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Explorer\RemoteComputer\NameSpace\{D6277990-4C6A-11CF-8D87-00AA0060F5BF}`
- 执行 `net use * /del /y`（**断开所有已映射的网络驱动器**）与 `net config server /hidden:no`。

**风险 / 副作用**：其他电脑无法再通过 `\\主机\C$` 访问管理共享；**已映射的网络驱动器会被断开**，请提前保存文件。

**恢复**：将 `AutoShareWks` / `AutoShareServer` 改回 `1` 并重启。

---

## 13. 刷新组策略（低风险）

**目的**：让策略改动立即生效。

**执行的改动**：`gpupdate /force`。

**副作用**：执行期间可能短暂卡顿，通常几秒到几十秒。

---

## 14. 重启打印后台服务（低风险）

**目的**：让打印机注册表与共享配置生效，清理卡住的打印任务。

**执行的改动**：

```powershell
net stop spooler /y
net start spooler
```

**副作用**：正在打印的任务会暂停；如果打印队列中有损坏的任务，重启后可能被清除。

---

## 整体恢复建议

1. **运行前创建系统还原点**（推荐）：`控制面板 → 系统 → 系统保护 → 创建`。
2. **恢复防火墙**：`netsh advfirewall set allprofiles state on`。
3. **禁用 Guest**：`net user guest /active:no`。
4. **关闭 SMB1**：`DISM /Online /Disable-Feature /FeatureName:SMB1Protocol /norestart`。
5. **恢复打印安全策略**：将 `RpcAuthnLevelPrivacyEnabled` 与 `RestrictDriverInstallationToAdministrators` 改回 `1`。
6. 如果问题较多，直接使用系统还原点回滚，或参考 Microsoft 官方文档在「本地安全策略」中恢复默认值。
