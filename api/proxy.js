// Vercel Serverless Function: CORS Proxy for Live API Testing
export default async function handler(req, res) {
  res.setHeader('Access-Control-Allow-Origin', '*');
  res.setHeader('Access-Control-Allow-Methods', 'GET, POST, PUT, DELETE, OPTIONS, PATCH');
  res.setHeader('Access-Control-Allow-Headers', '*');

  if (req.method === 'OPTIONS') {
    return res.status(200).end();
  }

  const targetUrl = req.query?.url;
  if (!targetUrl) {
    return res.status(400).json({ error: 'Missing target url parameter in query (?url=...)' });
  }

  // Only allow http/https target URLs
  if (!/^https?:\/\//i.test(String(targetUrl))) {
    return res.status(400).json({ error: 'Invalid target url: must start with http:// or https://' });
  }

  try {
    const headers = {
      'Content-Type': req.headers['content-type'] || 'application/json',
      'Accept': 'application/json',
    };

    if (req.headers['authorization']) {
      headers['Authorization'] = req.headers['authorization'];
    }
    if (req.headers['x-frappe-csrf-token']) {
      headers['X-Frappe-CSRF-Token'] = req.headers['x-frappe-csrf-token'];
    }
    if (req.headers['cookie']) {
      headers['Cookie'] = req.headers['cookie'];
    }
    if (req.headers['idempotency-key']) {
      headers['Idempotency-Key'] = req.headers['idempotency-key'];
    }

    const fetchOptions = {
      method: req.method,
      headers,
    };

    if (req.method !== 'GET' && req.method !== 'HEAD') {
      if (req.body !== undefined && req.body !== null && req.body !== '') {
        fetchOptions.body = typeof req.body === 'string' ? req.body : JSON.stringify(req.body);
      }
    }

    const upstreamResponse = await fetch(String(targetUrl), fetchOptions);
    const responseText = await upstreamResponse.text();

    res.status(upstreamResponse.status);
    const contentType = upstreamResponse.headers.get('content-type');
    res.setHeader('Content-Type', contentType || 'application/json');

    return res.send(responseText);
  } catch (error) {
    return res.status(502).json({
      error: 'Proxy execution failed',
      details: error?.message || String(error),
    });
  }
}
