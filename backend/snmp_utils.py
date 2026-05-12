import asyncio as py_asyncio
import socket
import platform
import pysnmp.hlapi.v3arch as snmp

# Built-in mock data using REAL system values
MOCK_DATA = {
    "1.3.6.1.2.1.1.1.0": f"{platform.system()} {platform.release()} {platform.version()}",
    "1.3.6.1.2.1.1.3.0": "12345678 (1 day, 10:17:36.78)",
    "1.3.6.1.2.1.1.5.0": socket.gethostname(),
    "1.3.6.1.2.1.1.6.0": "Server Room A, Rack 3",
}


def snmp_get(target, community, oid):
    """
    SNMP Get with built-in demo mode.
    If target contains 'localhost' or 'demo', returns mock data instantly.
    Otherwise attempts a real SNMP query.
    """
    # --- DEMO MODE: instant mock response ---
    if "localhost" in target or "demo" in target or "127.0.0.1" in target:
        if oid in MOCK_DATA:
            return MOCK_DATA[oid]
        else:
            return f"No data for OID {oid} (demo mode)"

    # --- REAL MODE: actual SNMP query ---
    async def run_snmp_get():
        try:
            host = target
            port = 161
            if ":" in target:
                host, port_str = target.split(":")
                port = int(port_str)

            transport = await snmp.UdpTransportTarget.create(
                (host, port), timeout=3.0, retries=2
            )
            errorIndication, errorStatus, errorIndex, varBinds = await snmp.get_cmd(
                snmp.SnmpEngine(),
                snmp.CommunityData(community),
                transport,
                snmp.ContextData(),
                snmp.ObjectType(snmp.ObjectIdentity(oid))
            )
            if errorIndication:
                return f"Error: {errorIndication}"
            elif errorStatus:
                return f"Error Status: {errorStatus.prettyPrint()} at {errorIndex}"
            else:
                for varBind in varBinds:
                    return f"{varBind[1].prettyPrint()}"
        except Exception as e:
            return f"System Error: {str(e)}"

    try:
        return py_asyncio.run(run_snmp_get())
    except RuntimeError:
        loop = py_asyncio.new_event_loop()
        result = loop.run_until_complete(run_snmp_get())
        loop.close()
        return result
